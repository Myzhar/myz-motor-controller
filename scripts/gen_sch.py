"""Generate the KiCad 7 schematic from design.py: an index page and one A4 sheet per function.

Every pin gets a net label (or a no-connect): a global label if the net goes to other sheets, a local one if not.
"""
import math
import os
import re
import uuid
from collections import defaultdict

import design as D

LIBDIR = "/usr/share/kicad/symbols"
PROJECT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hardware", "motor-sensor-control", "kicad")


SEED = uuid.uuid5(uuid.NAMESPACE_URL, D.PROJECT)
_count = {}


def uid(key="item"):
    """Same input, same identifiers: regenerating gives small diffs, and the PCB keeps its links to the symbols"""
    _count[key] = _count.get(key, 0) + 1
    return str(uuid.uuid5(SEED, f"{key}/{_count[key]}"))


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


ROOT = uid("root")
SHEET_UID = {s: uid(f"sheet {s}") for s, _ in D.SHEETS}
sheet, items, libs = "", [], {}      # the sheet being drawn
nets = defaultdict(set)
for _p in D.PARTS:
    for _net in _p["pins"].values():
        nets[_net].add(_p["group"])
GLOBAL = D.POWER_NETS | {n for n, s in nets.items() if len(s) > 1}


def sheet_path():
    return f"/{ROOT}/{SHEET_UID[sheet]}" if sheet else f"/{ROOT}"


def transform(at, p):
    x0, y0, rot = at
    px, py, pa = p[:3]
    r = math.radians(rot)
    rx, ry = px * math.cos(r) - py * math.sin(r), px * math.sin(r) + py * math.cos(r)
    return round(x0 + rx, 2), round(y0 - ry, 2), (pa + rot) % 360


def label(net, x, y, pa):
    ang, just = {0: (180, "right"), 180: (0, "left"), 90: (270, "right"), 270: (90, "left")}[int(pa)]
    kind = "global_label" if net in GLOBAL else "label"
    shape = " (shape passive)" if kind == "global_label" else ""
    extra = ' (property "Intersheetrefs" "" (at %.2f %.2f 0) (effects (font (size 1.27 1.27)) hide))' % (x, y) \
        if kind == "global_label" else ""
    items.append('  (%s "%s"%s (at %.2f %.2f %d) (fields_autoplaced) (effects (font (size 1 1)) '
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
    shown = 1 if p["ref"].startswith("TP") else 2      # a test pad's value is its net, already on the label
    ptxt = "\n".join('    (property "%s" "%s" (at %.2f %.2f 0) (effects (font (size 1.27 1.27))%s))'
                     % (k, v, px, py, "" if i < shown else " hide") for i, (k, v, px, py) in enumerate(props))
    puu = "\n".join('    (pin "%s" (uuid %s))' % (n, uid()) for n in pins)
    items.append('  (symbol (lib_id "%s") (at %.2f %.2f %d) (unit 1) (in_bom yes) (on_board yes) (dnp %s) (uuid %s)\n%s\n%s\n'
                 '    (instances (project "%s" (path "%s" (reference "%s") (unit 1))))\n  )'
                 % (lib_id, x, y, rot, "no" if p["fitted"] else "yes", uid(p["ref"]), ptxt, puu, D.PROJECT, sheet_path(), p["ref"]))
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


SMALL = ("R", "C", "D", "FB", "F", "TP", "H")
X0, X1, Y0, Y1 = 15.24, 284.0, 27.94, 200.0      # drawing area of an A4 page
TITLE_X, TITLE_Y = 184.0, 172.0                  # the title block takes the corner right of X and below Y


def cell(p):
    """Width and height of a part's cell"""
    kind = re.match(r"[A-Z]+", p["ref"]).group()
    if kind in ("H", "TP"):
        return 22.86, 22.86
    if kind in SMALL:
        return 38.1, 27.94
    npins = len(pins_of(libs.setdefault(p["sym"], lib_symbol(p["sym"]))))
    return 53.34, max(30.48, npins * 2.54 + 17.78)


def layout(plist, x0, x1, y):
    """Cells left to right, in rows: [(part, x, y, w, h)]"""
    cells, x, rowh = [], x0, 0.0
    for p in plist:
        w, h = cell(p)
        if x + w > x1:
            x, y, rowh = x0, y + rowh, 0.0
        cells.append((p, x, y, w, h))
        x += w
        rowh = max(rowh, h)
    return cells


def draw(plist, x0, x1, y0):
    for p, x, y, w, h in layout(plist, x0, x1, y0):
        assert y + h <= Y1 and (x + w <= TITLE_X or y + h <= TITLE_Y), f"{p['ref']} does not fit on sheet {sheet!r}"
        cx = round((x + w / 2) / 1.27) * 1.27
        cy = round((y + h / 2) / 1.27) * 1.27
        kind = re.match(r"[A-Z]+", p["ref"]).group()
        place(p, (cx, cy, 90 if kind in ("R", "C", "FB", "F") else 0))


def write(name, title, page):
    out = ["(kicad_sch (version 20230121) (generator eeschema)", f"  (uuid {uid('file ' + name)})" if sheet else f"  (uuid {ROOT})",
           '  (paper "A4")',
           '  (title_block (title "%s") (rev "%s") (comment 1 "%s")' % (D.BOARD_NAME, D.BOARD_REV, title),
           '    (comment 2 "%s") (comment 3 "%s"))' % (D.BOARD_LICENSE, D.BOARD_URL),
           "  (lib_symbols"] + ["    " + b.replace("\n", "\n    ") for b in libs.values()] + ["  )"] + items
    if not sheet:
        out.append('  (sheet_instances (path "/" (page "1")))')
    open(os.path.join(PROJECT_DIR, name + ".kicad_sch"), "w").write("\n".join(out + [")"]) + "\n")
    print(f"page {page}: {name}, {len(libs)} symbol types, {len(items)} items")


# One sheet per function
for page, (sheet, title) in enumerate(D.SHEETS, 2):
    items, libs = [], {}
    text(title, X0, 20.32, 2.5)
    plist = [p for p in D.PARTS if p["group"] == sheet]
    if sheet == "mcu":
        place(plist[0], (147.32, 101.6, 0))
    else:
        draw(plist, X0, X1, Y0)
    write(sheet, title, page)

# First page: index of the sheets, notes, power flags and mounting holes
sheet, items, libs = "", [], {}
text(f"{D.BOARD_NAME} v{D.BOARD_REV}", X0, 22.86, 4)
for i, note in enumerate((
        "STM32G474RET6: encoders TIM4/TIM3, RC TIM1, sonar echoes TIM8, triggers TIM15 one-pulse, Sabertooth USART1, Jetson USART2 (ROM bootloader port),",
        "CAN FD on FDCAN2 (TJA1051T/3), ToF I2C1 front / I2C3 rear. Pin map: scripts/pinmap.py. Generated by scripts/gen_sch.py: do not edit by hand.",
        "Firmware: disable the UCPD dead-battery pull-downs (PB4, PB6) first thing in main(). LEDs sink current; PC13-PC15 must never source current.",
        "Sabertooth: DIP switch 6 OFF (hardware E-stop on A1/A2), serial timeout set.")):
    text(note, X0, 30.48 + 5.08 * i, 1.5)
for i, (name, title) in enumerate(D.SHEETS):
    x, y, w, h = X0 + 66.04 * (i % 4), 60.96 + 27.94 * (i // 4), 58.42, 12.7
    items.append('  (sheet (at %.2f %.2f) (size %.2f %.2f) (fields_autoplaced) (stroke (width 0.1524) (type solid)) '
                 '(fill (color 0 0 0 0.0000)) (uuid %s)\n'
                 '    (property "Sheetname" "%s" (at %.2f %.2f 0) (effects (font (size 1.8 1.8)) (justify left bottom)))\n'
                 '    (property "Sheetfile" "%s.kicad_sch" (at %.2f %.2f 0) (effects (font (size 1.27 1.27)) (justify left top)))\n'
                 '    (instances (project "%s" (path "/%s" (page "%d"))))\n  )'
                 % (x, y, w, h, SHEET_UID[name], name, x, y - 0.7, name, x, y + h + 0.6, D.PROJECT, ROOT, i + 2))
    head = title.split(":")[0].split(" (")[0]
    text(f"Page {i + 2}: {head}", x + 2.54, y + 7.62, 1.5)

text("Mechanical", X0, 149.86, 2)
draw([p for p in D.PARTS if not p["group"]], X0, 120, 152.4)
# These nets are fed through passive parts, so ERC sees no source for them
libs["power:PWR_FLAG"] = lib_symbol("power:PWR_FLAG")
text("Power flags for ERC", 124.46, 149.86, 2)
for i, net in enumerate(D.FLAG_NETS):
    x, y, ref = 129.54 + 17.78 * i, 160.02, f"#FLG{i + 1:02d}"
    items.append('  (symbol (lib_id "power:PWR_FLAG") (at %.2f %.2f 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid %s)\n'
                 '    (property "Reference" "%s" (at %.2f %.2f 0) (effects (font (size 1.27 1.27)) hide))\n'
                 '    (property "Value" "PWR_FLAG" (at %.2f %.2f 0) (effects (font (size 1.27 1.27))))\n'
                 '    (pin "1" (uuid %s))\n'
                 '    (instances (project "%s" (path "%s" (reference "%s") (unit 1))))\n  )'
                 % (x, y, uid(ref), ref, x, y - 5.08, x, y - 3.81, uid(), D.PROJECT, sheet_path(), ref))
    label(net, x, y, 90)
write(D.PROJECT, "Index", 1)
print("symbols", len(D.PARTS), "pages", len(D.SHEETS) + 1)
