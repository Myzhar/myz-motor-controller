"""Generate carrier.kicad_sch (KiCad 7) from design.py using net labels on every pin."""
import math
import re
import uuid

import design as D

LIBDIR = "/usr/share/kicad/symbols"


def uid():
    return str(uuid.uuid4())


# ---------------------------------------------------------------- tiny s-expression helpers
def extract_block(text, start):
    depth = 0
    for i in range(start, len(text)):
        c = text[i]
        if c == '"':
            # skip strings
            j = i + 1
            while text[j] != '"':
                j += 2 if text[j] == "\\" else 1
            continue
        if c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return text[start:i + 1]
    raise ValueError("unbalanced")


def lib_symbol(lib_id):
    lib, name = lib_id.split(":")
    text = open(f"{LIBDIR}/{lib}.kicad_sym").read()
    m = re.search(r'\n  \(symbol "%s"' % re.escape(name), text)
    block = extract_block(text, m.start() + 3)
    block = block.replace(f'(symbol "{name}"', f'(symbol "{lib_id}"', 1)
    return block


def pins_of(block):
    pins = {}
    for m in re.finditer(r'\(pin \w+ \w+\s*\(at ([-\d.]+) ([-\d.]+) ([-\d.]+)\)\s*\(length ([\d.]+)\)'
                         r'.*?\(number "([^"]+)"', block, re.S):
        x, y, a, ln, num = m.groups()
        pins[num] = (float(x), float(y), float(a))
    return pins


# ---------------------------------------------------------------- custom module symbol
def module_symbol():
    left = [(f"{r}{i + 1}", s) for r in "AB" for i, s in enumerate(D.MODULE_ROWS[r])]
    right = [(f"{r}{i + 1}", s) for r in "CD" for i, s in enumerate(D.MODULE_ROWS[r])]
    n = len(left)
    top = (n - 1) * 2.54 / 2
    out = ['(symbol "Carrier:WeAct_G473_Mini" (pin_names (offset 1.016)) (in_bom yes) (on_board yes)',
           '  (property "Reference" "U" (at 0 %.2f 0) (effects (font (size 1.27 1.27))))' % (top + 3.81),
           '  (property "Value" "WeAct_G473_Mini" (at 0 %.2f 0) (effects (font (size 1.27 1.27))))' % (-top - 3.81),
           '  (property "Footprint" "Carrier:WeAct_G473_Mini_Socket" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
           '  (property "Datasheet" "https://github.com/WeActStudio/WeActStudio.STM32G474CoreBoard" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
           '  (symbol "WeAct_G473_Mini_0_1"',
           '    (rectangle (start -12.7 %.2f) (end 12.7 %.2f) (stroke (width 0.254) (type default)) (fill (type background)))' % (top + 2.54, -top - 2.54),
           '  )', '  (symbol "WeAct_G473_Mini_1_1"']
    for side, lst, x, ang in (("L", left, -17.78, 0), ("R", right, 17.78, 180)):
        for k, (num, name) in enumerate(lst):
            y = top - k * 2.54
            out.append('    (pin passive line (at %.2f %.2f %d) (length 5.08) (name "%s" (effects (font (size 1.27 1.27)))) '
                       '(number "%s" (effects (font (size 1.27 1.27)))))' % (x, y, ang, name, num))
    out += ['  )', ')']
    return "\n".join(out)


def lvc125_symbol():
    left = [("1", "~{1OE}"), ("2", "1A"), ("4", "~{2OE}"), ("5", "2A"), ("10", "~{3OE}"), ("9", "3A"),
            ("13", "~{4OE}"), ("12", "4A"), ("7", "GND")]
    right = [("14", "VCC"), ("3", "1Y"), ("6", "2Y"), ("8", "3Y"), ("11", "4Y")]
    top = (len(left) - 1) * 2.54 / 2
    out = ['(symbol "Carrier:74LVC125A" (pin_names (offset 1.016)) (in_bom yes) (on_board yes)',
           '  (property "Reference" "U" (at 0 %.2f 0) (effects (font (size 1.27 1.27))))' % (top + 3.81),
           '  (property "Value" "74LVC125A" (at 0 %.2f 0) (effects (font (size 1.27 1.27))))' % (-top - 3.81),
           '  (property "Footprint" "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
           '  (property "Datasheet" "https://assets.nexperia.com/documents/data-sheet/74LVC125A.pdf" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
           '  (symbol "74LVC125A_0_1"',
           '    (rectangle (start -7.62 %.2f) (end 7.62 %.2f) (stroke (width 0.254) (type default)) (fill (type background)))' % (top + 2.54, -top - 2.54),
           '  )', '  (symbol "74LVC125A_1_1"']
    for lst, x, ang in ((left, -12.7, 0), (right, 12.7, 180)):
        for k, (num, name) in enumerate(lst):
            y = top - k * 2.54
            kind = "power_in" if name in ("VCC", "GND") else ("output" if name.endswith("Y") else "input")
            out.append('    (pin %s line (at %.2f %.2f %d) (length 5.08) (name "%s" (effects (font (size 1.27 1.27)))) '
                       '(number "%s" (effects (font (size 1.27 1.27)))))' % (kind, x, y, ang, name, num))
    out += ['  )', ')']
    return "\n".join(out)


# ---------------------------------------------------------------- placement on the sheet
ROOT = uid()
items, libs = [], {}


def transform(sym_at, p):
    x0, y0, rot = sym_at
    px, py, pa = p
    r = math.radians(rot)
    rx = px * math.cos(r) - py * math.sin(r)
    ry = px * math.sin(r) + py * math.cos(r)
    return round(x0 + rx, 2), round(y0 - ry, 2), (pa + rot) % 360


def label(net, x, y, pin_angle):
    # pin_angle points from the pin end toward the body; text goes the other way
    if pin_angle == 0:      # body to the right, label to the left
        ang, just = 180, "right"
    elif pin_angle == 180:
        ang, just = 0, "left"
    elif pin_angle == 90:   # body above (y-up lib) -> on screen body is above, text downward
        ang, just = 270, "right"
    else:
        ang, just = 90, "left"
    items.append('  (label "%s" (at %.2f %.2f %d) (fields_autoplaced) (effects (font (size 1.27 1.27)) (justify %s bottom)) (uuid %s))'
                 % (net, x, y, ang if ang in (0, 180) else ang, just if ang in (0, 180) else just, uid()))


def place(ref, lib_id, value, fp, pins_net, at, desc=""):
    block = libs.get(lib_id) or (lvc125_symbol() if lib_id == "Carrier:74LVC125A" else
                                 module_symbol() if lib_id.startswith("Carrier:") else lib_symbol(lib_id))
    libs[lib_id] = block
    pins = pins_of(block)
    x, y, rot = at
    props = [
        '    (property "Reference" "%s" (at %.2f %.2f 0) (effects (font (size 1.27 1.27))))' % (ref, x + 2.54, y - 5.5),
        '    (property "Value" "%s" (at %.2f %.2f 0) (effects (font (size 1.27 1.27))))' % (value, x + 2.54, y + 5.8),
        '    (property "Footprint" "%s" (at %.2f %.2f 0) (effects (font (size 1.27 1.27)) hide))' % (fp, x, y),
        '    (property "Datasheet" "~" (at %.2f %.2f 0) (effects (font (size 1.27 1.27)) hide))' % (x, y),
        '    (property "Description" "%s" (at %.2f %.2f 0) (effects (font (size 1.27 1.27)) hide))' % (desc, x, y),
    ]
    pin_uuids = "\n".join('    (pin "%s" (uuid %s))' % (n, uid()) for n in pins)
    items.append('  (symbol (lib_id "%s") (at %.2f %.2f %d) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid %s)\n%s\n%s\n'
                 '    (instances (project "carrier" (path "/%s" (reference "%s") (unit 1))))\n  )'
                 % (lib_id, x, y, rot, uid(), "\n".join(props), pin_uuids, ROOT, ref))
    for num, p in pins.items():
        px, py, pa = transform(at, p)
        net = pins_net.get(num)
        if net:
            label(net, px, py, pa)
        else:
            items.append('  (no_connect (at %.2f %.2f) (uuid %s))' % (px, py, uid()))


def text(s, x, y, size=1.8):
    items.append('  (text "%s" (at %.2f %.2f 0) (effects (font (size %.2f %.2f)) (justify left bottom)) (uuid %s))'
                 % (s, x, y, size, size, uid()))


# Module in the middle
mod_nets = {f"{r}{i + 1}": D.MODULE_NETS.get(s) for r in "ABCD" for i, s in enumerate(D.MODULE_ROWS[r])}
place(D.MODULE_REF, "Carrier:WeAct_G473_Mini", "WeAct STM32G473CEU6 Mini", "Carrier:WeAct_G473_Mini_Socket",
      mod_nets, (256.54, 149.86, 0), D.MODULE_DESC)

# Other parts on a grid by group
grid = {
    "J": [(40.64, 53.34 + 25.4 * i) for i in range(9)] + [(340.36, 238.76)],
    "R": [(101.6 + 50.8 * (i % 2), 53.34 + 15.24 * (i // 2)) for i in range(16)] +
         [(203.2, 53.34 + 15.24 * k) for k in range(4)],
    "C": [(101.6 + 50.8 * (i % 2), 177.8 + 15.24 * (i // 2)) for i in range(12)],
    "D": [(330.2, 101.6), (330.2, 127.0)], "U": [(345.44, 165.1)], "H": [(320.04 + 12.7 * i, 205.74) for i in range(4)],
}
used = {k: 0 for k in grid}
for p in D.PARTS:
    key = "J" if p["ref"].startswith("J") else p["ref"][0]
    gx, gy = grid[key][used[key]]
    used[key] += 1
    rot = 90 if key in "RCD" else 0
    place(p["ref"], p["sym"], p["value"], p["fp"], p["pins"], (gx, gy, rot), p["desc"])

text("RC receiver (J10, 4 ch, S + -): U2 74LVC125A (3.3 V, 5 V tolerant inputs) to PA3 TIM2_CH4 / LPUART1_RX (PWM, PPM, SBUS, iBUS), PA1 TIM2_CH2, PA0 TIM2_CH1, PB2 TIM5_CH1. RC overrides the Jetson in firmware.", 30.48, 43.18, 1.5)
text("Motor IO Carrier v1.2 for WeAct STM32G473CEU6 Mini Core Board", 30.48, 22.86, 3)
text("Encoder 1 = TIM4 (PB6 CH1, PB7 CH2, PA8 ETR index). Encoder 2 = TIM3 (PB4 CH1, PB5 CH2), index via JP1: 1-2 PC11 EXTI (keeps SWO), 2-3 PB3 TIM3_ETR.", 30.48, 27.94, 1.5)
text("Sabertooth = USART2 (PA2 TX to S1, PA15 RX from S2). Jetson = USART1 (PA9 TX, PA10 RX). LOG = USART3 (PB10 TX, PB11 RX), 3.3 V only, for logs when SWO is off. AUX PB13/PB14 3.3 V only.", 30.48, 31.75, 1.5)
text("All 5 V inputs land on FT pins through 330 ohm + 100 pF. D1 keeps USB power from the module off the Sabertooth 5 V output.", 30.48, 35.56, 1.5)
text("Firmware: disable UCPD dead-battery pull-downs on PB4/PB6 at boot. Check module solder bridges SB3, SB5, SB6, SB7 are open.", 30.48, 39.37, 1.5)

sch = ["(kicad_sch (version 20230121) (generator eeschema)", f"  (uuid {ROOT})", '  (paper "A3")',
       '  (title_block (title "Motor IO Carrier") (rev "1.2") (comment 1 "Carrier for WeAct STM32G473CEU6 Mini Core Board"))',
       "  (lib_symbols"] + ["    " + b.replace("\n", "\n    ") for b in libs.values()] + ["  )"] + items + \
      ['  (sheet_instances (path "/" (page "1")))', ")"]
open("carrier.kicad_sch", "w").write("\n".join(sch) + "\n")
print("symbols", len(D.PARTS) + 1, "items", len(items))
