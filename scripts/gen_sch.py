"""Generate the KiCad 7 schematic from design.py: every pin gets a net label (or a no-connect)."""
import math
import os
import re
import uuid
from collections import defaultdict

import design as D

LIBDIR = "/usr/share/kicad/symbols"
PROJECT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hardware", "motor-sensor-control", "kicad")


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
    folder = PROJECT_DIR if lib == "MyzharBot" else LIBDIR
    text = open(f"{folder}/{lib}.kicad_sym").read()
    m = re.search(r'\n  \(symbol "%s"' % re.escape(name), text)
    return extract_block(text, m.start() + 3)


def lib_symbol(lib_id):
    """Flattened symbol block named lib_id (derived symbols resolve to their base graphics)."""
    lib, name = lib_id.split(":")
    block = raw_symbol(lib, name)
    m = re.search(r'\(extends "([^"]+)"\)', block)
    if m:
        base, derived = m.group(1), block
        block = raw_symbol(lib, base)
        # A derived symbol overrides its base's properties (as KiCad does when it flattens it)
        for p in re.finditer(r'\(property "([^"]+)"', derived):
            new = extract_block(derived, p.start())
            old = re.search(r'\(property "%s"' % re.escape(p.group(1)), block)
            if old:
                block = block.replace(extract_block(block, old.start()), new, 1)
        block = block.replace(f'(symbol "{base}_', f'(symbol "{name}_')
        block = block.replace(f'(symbol "{base}"', f'(symbol "{name}"', 1)
    return block.replace(f'(symbol "{name}"', f'(symbol "{lib_id}"', 1)


def pins_of(block):
    pins = {}
    for m in re.finditer(r'\(pin (\w+) \w+\s*\(at ([-\d.]+) ([-\d.]+) ([-\d.]+)\)\s*\(length [\d.]+\)[^(]*'
                         r'\(name "([^"]*)".*?\(number "([^"]+)"', block, re.S):
        kind, x, y, a, name, num = m.groups()
        pins[num] = (float(x), float(y), float(a), name, kind)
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
    half = 6 if len(pins) <= 2 or rot else max(8.0, max(abs(v[1]) for v in pins.values()) + 5.5)
    props = [
        ("Reference", p["ref"], x + 2.54, y - half),
        ("Value", p["value"], x + 2.54, y + half + (5.5 if p["ref"] == "U7" else 0.5)),    # U7: clear of its bottom labels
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
        elif pin[4] != "no_connect":      # those pins need no flag
            items.append('  (no_connect (at %.2f %.2f) (uuid %s))' % (px, py, uid()))


def text(s, x, y, size=1.8):
    items.append('  (text "%s" (at %.2f %.2f 0) (effects (font (size %.2f %.2f)) (justify left bottom)) (uuid %s))'
                 % (s, x, y, size, size, uid()))


# Layout on an A1 sheet (841 x 594 mm): MCU in the middle, one titled block per functional group,
# stacked in a left and a right column, then in the space under the MCU. Nets connect by label, so no wires are drawn.
mcu = D.PARTS[0]
place(mcu, (431.8, 297.18, 0))
SMALL = ("R", "C", "D", "FB", "F", "TP", "H")
cols = [[30.48, 365.0, 53.34], [497.84, 815.0, 53.34], [375.92, 488.0, 414.02]]     # x0, x1, current y
order = []
for p in D.PARTS[1:]:
    if p["group"] not in order:
        order.append(p["group"])


def cell(p):
    """Width and height of a part's cell"""
    kind = re.match(r"[A-Z]+", p["ref"]).group()
    if kind in ("H", "TP"):
        return 22.86, 22.86
    if kind in SMALL:
        return 35.56, 27.94
    npins = len(pins_of(libs.get(p["sym"]) or libs.setdefault(p["sym"], lib_symbol(p["sym"]))))
    return 55.88, max(35.56, npins * 2.54 + 17.78)


def layout(plist, x0, x1, y):
    """Cells left to right, in rows: [(part, x, y, w, h)] and the y after the block"""
    cells, x, rowh = [], x0, 0.0
    for p in plist:
        w, h = cell(p)
        if x + w > x1:
            x, y, rowh = x0, y + rowh, 0.0
        cells.append((p, x, y, w, h))
        x += w
        rowh = max(rowh, h)
    return cells, y + rowh + 7.62


for g in order:
    plist = [p for p in D.PARTS[1:] if p["group"] == g]
    # The column where the block ends highest on the sheet
    col = min(cols, key=lambda c: layout(plist, c[0], c[1], c[2] + 5.08)[1])
    text(g, col[0], col[2], 2.2)
    cells, col[2] = layout(plist, col[0], col[1], col[2] + 5.08)
    for p, x, y, w, h in cells:
        cx = round((x + w / 2) / 1.27) * 1.27
        cy = round((y + h / 2) / 1.27) * 1.27
        kind = re.match(r"[A-Z]+", p["ref"]).group()
        place(p, (cx, cy, 90 if kind in ("R", "C", "FB", "F") else 0))
print("column ends (max 575):", [round(c[2]) for c in cols])
assert max(c[2] for c in cols) <= 575, "the sheet is full: move a group or use a larger sheet"

# Power flags, under the MCU: these nets are fed through passive parts, so ERC sees no source for them
libs["power:PWR_FLAG"] = lib_symbol("power:PWR_FLAG")
text("Power flags for ERC", 401.32, 375.92, 2.2)
for i, net in enumerate(D.FLAG_NETS):
    x, y, ref = 408.94 + 25.4 * i, 391.16, f"#FLG{i + 1:02d}"
    items.append('  (symbol (lib_id "power:PWR_FLAG") (at %.2f %.2f 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid %s)\n'
                 '    (property "Reference" "%s" (at %.2f %.2f 0) (effects (font (size 1.27 1.27)) hide))\n'
                 '    (property "Value" "PWR_FLAG" (at %.2f %.2f 0) (effects (font (size 1.27 1.27))))\n'
                 '    (pin "1" (uuid %s))\n'
                 '    (instances (project "%s" (path "/%s" (reference "%s") (unit 1))))\n  )'
                 % (x, y, uid(), ref, x, y - 5.08, x, y - 3.81, uid(), D.PROJECT, ROOT, ref))
    label(net, x, y, 90)

text(f"{D.BOARD_NAME} v{D.BOARD_REV}", 38.1, 30.48, 4)
text("STM32G474RET6: encoders TIM4/TIM3, RC TIM1, sonar echoes TIM8, triggers TIM15 one-pulse, Sabertooth USART1, "
     "Jetson USART2 (ROM bootloader port), CAN FD on FDCAN2 (TJA1051T/3), ToF I2C1 front / I2C3 rear. Pin map: scripts/pinmap.py", 38.1, 38.1, 2)
text("Firmware: disable UCPD dead-battery pull-downs (PB4, PB6) first thing in main(). LEDs sink current; "
     "PC13-PC15 must never source current. Sabertooth: DIP switch 6 OFF (hardware E-stop on A1/A2), serial timeout set.", 38.1, 43.18, 2)

sch = ["(kicad_sch (version 20230121) (generator eeschema)", f"  (uuid {ROOT})", '  (paper "A1")',
       '  (title_block (title "%s") (rev "%s") (comment 1 "STM32G474RET6, motor control, sonar and ToF bumper"))'
       % (D.BOARD_NAME, D.BOARD_REV),
       "  (lib_symbols"] + ["    " + b.replace("\n", "\n    ") for b in libs.values()] + ["  )"] + items + \
      ['  (sheet_instances (path "/" (page "1")))', ")"]
open(os.path.join(PROJECT_DIR, f"{D.PROJECT}.kicad_sch"), "w").write("\n".join(sch) + "\n")
print("symbols", len(D.PARTS), "items", len(items))
