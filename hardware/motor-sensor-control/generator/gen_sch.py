"""Generate the KiCad 7 schematic from design.py: every pin gets a net label (or a no-connect)."""
import math
import re
import uuid
from collections import defaultdict

import design as D

LIBDIR = "/usr/share/kicad/symbols"


def uid():
    return str(uuid.uuid4())


def extract_block(text, start):
    depth, i = 0, start
    while i < len(text):
        c = text[i]
        if c == '"':
            i += 1
            while text[i] != '"':
                i += 2 if text[i] == "\\" else 1
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return text[start:i + 1]
        i += 1
    raise ValueError("unbalanced")


def raw_symbol(lib, name):
    text = open(f"{LIBDIR}/{lib}.kicad_sym").read()
    m = re.search(r'\n  \(symbol "%s"' % re.escape(name), text)
    return extract_block(text, m.start() + 3)


def lib_symbol(lib_id):
    """Flattened symbol block named lib_id (derived symbols resolve to their base graphics)."""
    lib, name = lib_id.split(":")
    block = raw_symbol(lib, name)
    m = re.search(r'\(extends "([^"]+)"\)', block)
    if m:
        base = m.group(1)
        block = raw_symbol(lib, base)
        block = block.replace(f'(symbol "{base}_', f'(symbol "{name}_')
        block = block.replace(f'(symbol "{base}"', f'(symbol "{name}"', 1)
    return block.replace(f'(symbol "{name}"', f'(symbol "{lib_id}"', 1)


def pins_of(block):
    pins = {}
    for m in re.finditer(r'\(pin (\w+) \w+\s*\(at ([-\d.]+) ([-\d.]+) ([-\d.]+)\)\s*\(length [\d.]+\)[^(]*'
                         r'\(name "([^"]*)".*?\(number "([^"]+)"', block, re.S):
        kind, x, y, a, name, num = m.groups()
        pins[num] = (float(x), float(y), float(a), name)
    return pins


ROOT = uid()
items, libs = [], {}


def transform(at, p):
    x0, y0, rot = at
    px, py, pa = p[:3]
    r = math.radians(rot)
    rx, ry = px * math.cos(r) - py * math.sin(r), px * math.sin(r) + py * math.cos(r)
    return round(x0 + rx, 2), round(y0 - ry, 2), (pa + rot) % 360


def label(net, x, y, pa):
    ang, just = {0: (180, "right"), 180: (0, "left"), 90: (270, "right"), 270: (90, "left")}[int(pa)]
    kind = "global_label" if net in D.POWER_NETS else "label"
    shape = " (shape passive)" if kind == "global_label" else ""
    extra = ' (property "Intersheetrefs" "" (at %.2f %.2f 0) (effects (font (size 1.27 1.27)) hide))' % (x, y) \
        if kind == "global_label" else ""
    items.append('  (%s "%s"%s (at %.2f %.2f %d) (fields_autoplaced) (effects (font (size 1.27 1.27)) '
                 '(justify %s)) (uuid %s)%s)' % (kind, net, shape, x, y, ang, just, uid(), extra))


def place(p, at):
    lib_id = p["sym"]
    block = libs.setdefault(lib_id, lib_symbol(lib_id))
    pins = pins_of(block)
    x, y, rot = at
    is_mcu = p["ref"] == "U1"
    props = [
        ("Reference", p["ref"], x + 2.54, y - 6),
        ("Value", p["value"], x + 2.54, y + 6.5),
        ("Footprint", p["fp"], x, y), ("Datasheet", "~", x, y), ("Description", p["desc"], x, y),
        ("LCSC", p["lcsc"], x, y), ("MPN", p["mpn"], x, y),
    ]
    if is_mcu:
        props[0] = ("Reference", "U1", x - 15, y - 49)
        props[1] = ("Value", p["value"], x + 20, y - 49)
    ptxt = "\n".join('    (property "%s" "%s" (at %.2f %.2f 0) (effects (font (size 1.27 1.27))%s))'
                     % (k, v, px, py, "" if i < 2 else " hide") for i, (k, v, px, py) in enumerate(props))
    puu = "\n".join('    (pin "%s" (uuid %s))' % (n, uid()) for n in pins)
    items.append('  (symbol (lib_id "%s") (at %.2f %.2f %d) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid %s)\n%s\n%s\n'
                 '    (instances (project "%s" (path "/%s" (reference "%s") (unit 1))))\n  )'
                 % (lib_id, x, y, rot, uid(), ptxt, puu, D.PROJECT, ROOT, p["ref"]))
    done = set()
    for num, pin in pins.items():
        net = p["pins"].get(pin[3]) if is_mcu else p["pins"].get(num)
        px, py, pa = transform(at, pin)
        if (px, py) in done:
            continue
        done.add((px, py))
        if net:
            label(net, px, py, pa)
        else:
            items.append('  (no_connect (at %.2f %.2f) (uuid %s))' % (px, py, uid()))


def text(s, x, y, size=1.8):
    items.append('  (text "%s" (at %.2f %.2f 0) (effects (font (size %.2f %.2f)) (justify left bottom)) (uuid %s))'
                 % (s, x, y, size, size, uid()))


# Layout on an A1 sheet (841 x 594 mm): MCU in the middle, groups of small parts on grids
mcu = D.PARTS[0]
place(mcu, (419.1, 297.18, 0))
groups = defaultdict(list)
for p in D.PARTS[1:]:
    groups[re.match(r"[A-Z]+", p["ref"]).group()].append(p)
origins = {"J": (38.1, 63.5, 30.48, 6), "R": (515.62, 58.42, 34.29, 9), "C": (515.62, 386.08, 34.29, 9),
           "D": (190.5, 393.7, 22.86, 6), "U": (254.0, 101.6, 50.8, 3), "Q": (190.5, 177.8, 25.4, 1),
           "F": (228.6, 177.8, 25.4, 1), "FB": (254.0, 177.8, 25.4, 1), "Y": (279.4, 177.8, 25.4, 1),
           "SW": (190.5, 228.6, 25.4, 2), "TP": (279.4, 228.6, 25.4, 1), "JP": (304.8, 228.6, 25.4, 1), "H": (190.5, 520.7, 15.24, 4)}
for g, plist in groups.items():
    x0, y0, step, cols = origins[g]
    for k, p in enumerate(plist):
        rot = 90 if g in ("R", "C", "D", "FB", "F") else 0
        rowstep = 33.02 if g in ("R", "C", "D") else (step if g != "J" else 27.94)
        place(p, (x0 + step * (k % cols), y0 + rowstep * (k // cols), rot))

text(f"{D.BOARD_NAME} v{D.BOARD_REV}", 38.1, 30.48, 4)
text("STM32G474RET6: encoders TIM4/TIM3, RC TIM1, sonar echoes TIM8, triggers TIM15 one-pulse, Sabertooth USART1, "
     "Jetson USART2 (ROM bootloader port), CAN FD on FDCAN2 (TJA1051T/3), ToF I2C1 front / I2C3 rear. Pin map: generator/pinmap.py", 38.1, 38.1, 2)
text("Firmware: disable UCPD dead-battery pull-downs (PB4, PB6) first thing in main(). LEDs sink current; "
     "PC13-PC15 must never source current.", 38.1, 43.18, 2)

sch = ["(kicad_sch (version 20230121) (generator eeschema)", f"  (uuid {ROOT})", '  (paper "A1")',
       '  (title_block (title "%s") (rev "%s") (comment 1 "STM32G474RET6, motor control, sonar and ToF bumper"))'
       % (D.BOARD_NAME, D.BOARD_REV),
       "  (lib_symbols"] + ["    " + b.replace("\n", "\n    ") for b in libs.values()] + ["  )"] + items + \
      ['  (sheet_instances (path "/" (page "1")))', ")"]
import os
os.makedirs("../kicad", exist_ok=True)
open(f"../kicad/{D.PROJECT}.kicad_sch", "w").write("\n".join(sch) + "\n")
print("symbols", len(D.PARTS), "items", len(items))
