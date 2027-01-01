"""Build the unrouted PCB from design.py, placement.json and the schematic netlist, and export a Specctra DSN.

Run gen_sch.py first. Net names and pin assignments come from the netlist that kicad-cli exports, so the board
always matches the schematic. placement.json holds [x, y, rotation] of every part in mm from the top left corner.
"""
import json
import math
import os
import re
import subprocess
import tempfile
import uuid

import pcbnew

import design as D
from pinmap import PINMAP
from placement_info import B, BUILD, F, FPLIB, H, HERE, KICAD, OX, OY, POS, V, W, mm, TRACK, CLEARANCE, VIA, DRILL, RULER


def Vrel(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


def netlist():
    """{(ref, pin): net name} from the schematic"""
    out = os.path.join(tempfile.mkdtemp(), "n.net")
    subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadsexpr", "-o", out,
                    os.path.join(KICAD, D.PROJECT + ".kicad_sch")], check=True, capture_output=True)
    pins, name = {}, None
    for m in re.finditer(r'\(net \(code "?\d+"?\) \(name "([^"]*)"\)|\(node \(ref "([^"]+)"\) \(pin "([^"]+)"', open(out).read()):
        if m.group(1) is not None:
            name = m.group(1)
        else:
            pins[m.group(2), m.group(3)] = name
    return pins


def symbol_path(p):
    """Same identifiers as gen_sch.py: they link each footprint to its symbol"""
    seed = uuid.uuid5(uuid.NAMESPACE_URL, D.PROJECT)
    sheet = f"/{uuid.uuid5(seed, 'sheet ' + p['group'] + '/1')}" if p["group"] else ""
    return pcbnew.KIID_PATH(f"{sheet}/{uuid.uuid5(seed, p['ref'] + '/1')}")


board = pcbnew.BOARD()
ds = board.GetDesignSettings()
nc = ds.m_NetSettings.m_DefaultNetClass
nc.SetTrackWidth(mm(TRACK)); nc.SetClearance(mm(CLEARANCE)); nc.SetViaDiameter(mm(VIA)); nc.SetViaDrill(mm(DRILL))
ds.m_MinClearance = mm(CLEARANCE); ds.m_TrackMinWidth = mm(TRACK); ds.m_ViasMinSize = mm(VIA)
ds.m_MinThroughDrill = mm(0.3); ds.m_CopperEdgeClearance = mm(0.4)
tb = board.GetTitleBlock()
tb.SetTitle(D.BOARD_NAME); tb.SetRevision(D.BOARD_REV); tb.SetComment(0, D.BOARD_LICENSE); tb.SetComment(1, D.BOARD_URL)

PINS, nets = netlist(), {}
for name in sorted(set(PINS.values())):
    nets[name] = pcbnew.NETINFO_ITEM(board, name)
    board.Add(nets[name])


def seg(layer, a, b, w=0.12):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(layer); s.SetWidth(mm(w)); s.SetStart(V(*a)); s.SetEnd(V(*b))
    board.Add(s)


# ---- outline; small corner radius, so the rulers start at the corner
r = 1.0
for a, b in (((r, 0), (W - r, 0)), ((W, r), (W, H - r)), ((W - r, H), (r, H)), ((0, H - r), (0, r))):
    seg(pcbnew.Edge_Cuts, a, b, 0.1)
for c, s in (((r, r), (0, r)), ((W - r, r), (W - r, 0)), ((W - r, H - r), (W, H - r)), ((r, H - r), (r, H))):
    arc = pcbnew.PCB_SHAPE(board)
    arc.SetShape(pcbnew.SHAPE_T_ARC); arc.SetLayer(pcbnew.Edge_Cuts); arc.SetWidth(mm(0.1))
    arc.SetCenter(V(*c)); arc.SetStart(V(*s)); arc.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(90, pcbnew.DEGREES_T))
    board.Add(arc)


# ---- parts
def rc_header():
    """3 x 4 servo header: 4 channel rows (y) of S, +, - (x), pad number 3*row + col + 1 (from v1.2)"""
    f = pcbnew.FOOTPRINT(board)
    f.SetAttributes(pcbnew.FP_THROUGH_HOLE)
    for i in range(12):
        p = pcbnew.PAD(f)
        p.SetNumber(str(i + 1)); p.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
        p.SetShape(pcbnew.PAD_SHAPE_RECT if i == 0 else pcbnew.PAD_SHAPE_CIRCLE)
        p.SetSize(Vrel(1.7, 1.7)); p.SetDrillSize(Vrel(1, 1)); p.SetLayerSet(p.PTHMask())
        p.SetPos0(Vrel(2.54 * (i % 3), 2.54 * (i // 3))); p.SetPosition(Vrel(2.54 * (i % 3), 2.54 * (i // 3)))
        f.Add(p)
    for layer, m, w in ((pcbnew.F_SilkS, 1.33, 0.12), (pcbnew.F_Fab, 1.27, 0.1), (pcbnew.F_CrtYd, 1.8, 0.05)):
        x1, y1, x2, y2 = -m, -m, 5.08 + m, 7.62 + m
        for a, b, c, d in ((x1, y1, x2, y1), (x2, y1, x2, y2), (x2, y2, x1, y2), (x1, y2, x1, y1)):
            g = pcbnew.FP_SHAPE(f)
            g.SetShape(pcbnew.SHAPE_T_SEGMENT); g.SetLayer(layer); g.SetWidth(mm(w))
            g.SetStart0(Vrel(a, b)); g.SetEnd0(Vrel(c, d))
            f.Add(g); g.SetDrawCoord()
    return f


fps = {}
for p in D.PARTS:
    lib, name = p["fp"].split(":")
    fp = rc_header() if lib == "Carrier" else pcbnew.FootprintLoad(f"{KICAD if lib == 'MyzharBot' else FPLIB}/{lib}.pretty", name)
    fp.SetFPID(pcbnew.LIB_ID(lib, name)); fp.SetReference(p["ref"]); fp.SetValue(p["value"]); fp.SetPath(symbol_path(p))
    board.Add(fp)
    x, y, rot = POS[p["ref"]]
    fp.SetPosition(V(x, y)); fp.SetOrientationDegrees(rot)
    for pad in fp.Pads():
        n = PINS.get((p["ref"], pad.GetNumber()))
        if n:
            pad.SetNet(nets[n])
        if p["ref"] == "U7" and pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
            pad.SetDrillSize(Vrel(DRILL, DRILL)); pad.SetSize(Vrel(VIA + 0.1, VIA + 0.1))     # library: 0.2 mm holes, extra cost
    fp.Value().SetVisible(False); fp.Reference().SetVisible(False)
    if not p["fitted"]:
        fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_EXCLUDE_FROM_BOM)
    fps[p["ref"]] = fp
assert set(POS) == set(fps), "placement.json does not match the parts in design.py"

# ---- silkscreen
taken = []      # rectangles in mm that text must avoid
for fp in fps.values():
    for pad in fp.Pads():
        b = pad.GetBoundingBox()
        taken.append((b.GetLeft(), b.GetTop(), b.GetRight(), b.GetBottom()))
    for g in fp.GraphicalItems():
        if g.GetLayer() == pcbnew.F_SilkS:
            b = g.GetBoundingBox()
            taken.append((b.GetLeft(), b.GetTop(), b.GetRight(), b.GetBottom()))
taken = [tuple(v / 1e6 - o for v, o in zip(t, (OX, OY, OX, OY))) for t in taken]
for ref, fp in fps.items():     # bodies of the tall parts: text under them cannot be read
    if ref[0] in "JHUSY":
        xs, ys = [], []
        for g in fp.GraphicalItems():
            if g.GetLayer() == pcbnew.F_Fab and isinstance(g, pcbnew.FP_SHAPE):
                b = g.GetBoundingBox(); xs += [b.GetLeft(), b.GetRight()]; ys += [b.GetTop(), b.GetBottom()]
        if ref[0] == "H":
            x, y = POS[ref][:2]; taken.append((x - 3.4, y - 3.4, x + 3.4, y + 3.4))
        elif xs:
            taken.append((min(xs) / 1e6 - OX, min(ys) / 1e6 - OY, max(xs) / 1e6 - OX, max(ys) / 1e6 - OY))


def box(s, x, y, size, rot):
    w, h = len(s) * size * 0.93, size * 1.15
    if rot % 180:
        w, h = h, w
    return x - w / 2, y - h / 2, x + w / 2, y + h / 2


def free(b, m=0.12):
    return (b[0] > RULER and b[1] > RULER and b[2] < W - RULER and b[3] < H - RULER and
            all(b[2] + m <= t[0] or t[2] + m <= b[0] or b[3] + m <= t[1] or t[3] + m <= b[1] for t in taken))


def style(t, size, rot, bold=False):
    t.SetTextSize(Vrel(size * 0.9, size)); t.SetTextThickness(mm(size * (0.2 if bold else 0.16)))
    t.SetTextAngle(pcbnew.EDA_ANGLE(rot, pcbnew.DEGREES_T))


def silk(s, x, y, size=0.8, rot=0, bold=False, layer=pcbnew.F_SilkS):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s); t.SetLayer(layer); style(t, size, rot, bold); t.SetPosition(V(x, y))
    if layer == pcbnew.B_SilkS:
        t.SetMirrored(True)
    else:
        taken.append(box(s, x, y, size, rot))
    board.Add(t)


LOGO = json.load(open(os.path.join(HERE, "logo_polys.json")))      # made by make_logo.py of the v1.2 carrier


def logo(x, y, scale, layer):
    """MyzharBot logo centred on x, y; mirrored on the back, so it reads correctly from there"""
    k = -scale if layer == pcbnew.B_SilkS else scale
    for pg in LOGO["polys"]:
        ps = pcbnew.SHAPE_POLY_SET()
        ps.NewOutline()
        for a, b in pg["outline"]:
            v = V(x + k * a, y + scale * b); ps.Append(v.x, v.y)
        for h in pg["holes"]:
            hi = ps.NewHole(0)
            for a, b in h:
                v = V(x + k * a, y + scale * b); ps.Append(v.x, v.y, 0, hi)
        ps.Fracture(pcbnew.SHAPE_POLY_SET.PM_FAST)
        for i in range(ps.OutlineCount()):
            one = pcbnew.SHAPE_POLY_SET(); one.AddOutline(ps.Outline(i))
            g = pcbnew.PCB_SHAPE(board)
            g.SetShape(pcbnew.SHAPE_T_POLY); g.SetPolyShape(one); g.SetFilled(True); g.SetWidth(0); g.SetLayer(layer)
            board.Add(g)


def place_logo(cx, top, bottom, name="MyzharBot", scale=0.6, size=1.2, gap=0.8):
    """Logo with the robot's name below it, centred in the free zone around cx: from `top` to `bottom`,
    and between the nearest parts or texts on the left and on the right. The space it takes is then kept free."""
    side = [t for t in taken if t[1] < bottom - 0.2 and t[3] > top + 0.2]
    x0, x1 = max(t[2] for t in side if t[2] < cx), min(t[0] for t in side if t[0] > cx)
    w, h = LOGO["w"] * scale, LOGO["h"] * scale
    x, y = (x0 + x1) / 2, (top + bottom - gap - size) / 2
    if x1 - x0 < w + 1 or bottom - top < h + gap + size + 1 or not free((x0, top + 0.2, x1, bottom - 0.2), 0):
        return "no room"
    logo(x, y, scale, pcbnew.F_SilkS)
    silk(name, x, y + h / 2 + gap + size / 2, size, 0, True)
    half = max(w, text_width(name, True) * size) / 2 + 0.5
    taken.append((x - half, top, x + half, bottom))
    return f"{w:.1f} x {h:.1f} mm at {x:.2f}, {y:.2f}; top and bottom {(bottom - top - h - gap - size) / 2:.2f} mm, zone {x0:.2f} to {x1:.2f}"


def near(b, x, y, w, h):
    """Gap between a body and a text"""
    return math.hypot(max(abs(x - b[0]) - b[2] - w, 0), max(abs(y - b[1]) - b[3] - h, 0))


def place_near(s, cx, cy, hw, hh, size, reach, rots=(0, 90)):
    """Nearest free spot for a text around a body of half size hw x hh"""
    best = None
    for rot in rots:
        w, h = len(s) * size * 0.93 / 2, size * 0.6
        if rot:
            w, h = h, w
        x = -hw - w - reach
        while x <= hw + w + reach:
            y = -hh - h - reach
            while y <= hh + h + reach:
                if abs(x) >= hw + w or abs(y) >= hh + h:
                    d = max(abs(x) - hw - w, 0) + max(abs(y) - hh - h, 0) + 0.5 * min(abs(x), abs(y)) + (0.2 if rot else 0)
                    if best is None or d < best[0]:      # a name must not sit closer to another part than to its own
                        d += 1.5 * any(r != s and r[0] != "H" and near(b, cx + x, cy + y, w, h) < near((cx, cy, hw, hh), cx + x, cy + y, w, h)
                                       for r, b in bodies.items())
                    if (best is None or d < best[0]) and free(box(s, cx + x, cy + y, size, rot)):
                        best = d, cx + x, cy + y, rot
                y += 0.2
            x += 0.2
    return best and best[1:]


def body(fp):
    xs, ys = [], []
    for g in fp.GraphicalItems():
        if g.GetLayer() == pcbnew.F_CrtYd:
            b = g.GetBoundingBox(); xs += [b.GetLeft(), b.GetRight()]; ys += [b.GetTop(), b.GetBottom()]
    x0, x1, y0, y1 = min(xs) / 1e6 - OX, max(xs) / 1e6 - OX, min(ys) / 1e6 - OY, max(ys) / 1e6 - OY
    return (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2 - 0.1, (y1 - y0) / 2 - 0.1


SITE = "https://myzhar.tech"
bodies = {r: body(f) for r, f in fps.items()}
ENC, TOF, SON = "B 5V A X G", "3V3 G SCL SDA INT XSH", "NC G ECH TRG 5V"
PIN_NAMES = {"J2": ENC, "J3": ENC, "J4": "5V 0V S1 S2 A1 A2", "J5": "G TX RX", "J6": "5V LP", "J7": "V+ H L G", "J18": "V+ H L G",
             **{f"J{i}": SON for i in range(10, 14)}, **{f"J{i}": TOF for i in range(14, 18)}}
NAMES = {"J2": "ENC1", "J3": "ENC2", "J4": "SABERTOOTH", "J5": "JETSON", "J6": "E-STOP", "J7": "CAN", "J18": "CAN", "J8": "SWD",
         "J9": "RC IN", "R81": "CAN TERM 120R", "SW1": "RESET", "SW2": "BOOT", "D2": "PWR",
         **{f"J{9 + i}": f"SONAR{i}" for i in range(1, 5)}, **{f"J{13 + i}": f"TOF{i}" for i in range(1, 5)}}


def inner(ref):
    """Direction from a connector to the inside of the board: GH has its pins there, PA has its latch there;
    the pin headers of the encoders are on the left edge"""
    if ref in ("J2", "J3"):
        return 1, 0
    a = math.radians(POS[ref][2])
    k = 1 if "JST_GH" in str(fps[ref].GetFPID().GetLibItemName()) else -1
    return round(k * math.sin(a)), round(k * math.cos(a))


def text_width(s, bold):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s); style(t, 1.0, 0, bold)
    b = t.GetEffectiveTextShape().BBox()
    return b.GetWidth() / 1e6


for ref, names in PIN_NAMES.items():        # across the row of pins, all starting on the same line: the pitch is too small for text along it
    ux, uy = inner(ref)
    start = 1.9 if ref in ("J2", "J3") else 3.1 if "JST_GH" in str(fps[ref].GetFPID().GetLibItemName()) else 3.55
    for i, s in enumerate(names.split(), 1):
        q = next(p for p in fps[ref].Pads() if p.GetNumber() == str(i)).GetPosition()
        px, py = (q.x / 1e6 - OX, POS[ref][1]) if uy else (POS[ref][0], q.y / 1e6 - OY)
        w = text_width(s, False) * 0.8
        cx, cy = px + ux * (start + w / 2), py + uy * (start + w / 2)
        silk(s, cx, cy, 0.8, 90 if uy else 0)
        taken[-1] = (cx - 0.45, cy - w / 2, cx + 0.45, cy + w / 2) if uy else (cx - w / 2, cy - 0.45, cx + w / 2, cy + 0.45)
x, y, _ = POS["J8"]
for i, s in enumerate("3V3 CLK G DIO RST SWO".split()):
    silk(s, x - 2.75, y + 2.54 * i, 0.8)
x, y, _ = POS["J9"]
for i in range(4):
    silk(str(i + 1), x - 2.0, y + 2.54 * i, 0.8)
for i, s in enumerate("S+-"):
    silk(s, x + 2.54 * i, y - 1.95, 0.8)
silk("HB", POS["D5"][0] - 2.9, POS["D5"][1], 1.0, 0, True)


def beside(ref, s):
    """Free spot for a connector's name on its inner side, next to the pin names, so it cannot be read as its neighbour's"""
    cx, cy, hw, hh = body(fps[ref])
    best, (ux, uy) = None, inner(ref)
    half = max(hw, hh)
    for i in range(12):
        for j in range(-40, 41):
            d, k = min(hw, hh) + 2.3 + 0.25 * i, 0.25 * j
            if abs(k) > half - 1:
                continue
            x, y = cx + ux * d + (0 if ux else k), cy + uy * d + (k if ux else 0)
            c = abs(k) + 3 * 0.25 * i
            if (best is None or c < best[0]) and free(box(s, x, y, 1.0, 90 if ux else 0)):
                best = c, x, y, 90 if ux else 0
    return best and best[1:]


def fixed(ref, s):
    """Header names go along the pin numbers or names, the Sabertooth name along its pins, closer to the parts,
    the termination name goes below its two resistors"""
    x, y, _ = POS[ref]
    if ref == "J4":
        cx, cy, hw, hh = body(fps[ref])
        spots = [(x + 6.2, cy + k * 0.1 * j, 90) for j in range(60) for k in (-1, 1)]
    elif ref == "R81":
        cx, cy, hw, hh = body(fps["R55"])
        cx = (cx + x) / 2
        spots = sorted(((cx + 0.1 * i, cy + hh + 0.05 * j, 0) for i in range(-25, 26) for j in range(14, 34)),
                       key=lambda c: abs(c[0] - cx) + c[1] - cy)
    else:
        dx, dy = {"J8": (-4.6, 6.35), "J9": (-3.2, 3.81)}[ref]
        spots = [(x + dx - 0.1 * i, y + dy + k * 0.25 * j, 90) for i in range(12) for j in range(12) for k in (1, -1)]
    return next((c for c in spots if free(box(s, *c[:2], 1.0, c[2]), 0.05)), None)


LED_OF = {**{f"J{13 + i}": f"D{9 + i}" for i in range(1, 5)}, **{f"J{9 + i}": f"D{5 + i}" for i in range(1, 5)}}    # ToF, sonars
LED_W, LED_OFF = 2.72, -0.13        # drawn width of an 0603 LED and offset of its middle from its origin


def label(ref, s, spot):
    """Reference and name ("J4 SABERTOOTH") as one label on the line found for the name, centred on the connector's pins;
    a connector with a status LED has it at the end of the label, and the whole group is centred"""
    ps = [p.GetPosition() for p in fps[ref].Pads() if p.GetNumber()]
    x, y, rot = spot
    along = [(p.y / 1e6 - OY) if rot else (p.x / 1e6 - OX) for p in ps]
    mid, a, b, gap = (min(along) + max(along)) / 2, text_width(ref, False), text_width(s, True), 0.75
    half = (a + gap + b) / 2
    if ref in LED_OF:
        mid -= (gap + LED_W) / 2
        y, want = POS[LED_OF[ref]][1], mid + half + gap + LED_W / 2 - LED_OFF
        if abs(POS[LED_OF[ref]][0] - want) > 0.05:
            print(f"placement: {LED_OF[ref]} should be at x {want:.2f}")
    for off in sorted((0.05 * k for k in range(-120, 121)), key=abs):
        c = mid + off
        area = (x - 0.6, c - half, x + 0.6, c + half) if rot else (c - half, y - 0.6, c + half, y + 0.6)
        if free(area, 0.1):
            break
    else:
        missing.append(ref + " " + s)
        return spot
    k = -1 if rot else 1        # vertical text reads upwards
    for t, d, bold in ((ref, -half + a / 2, False), (s, half - b / 2, True)):
        silk(t, *((x, c + k * d) if rot else (c + d, y)), 1.0, rot, bold)
        taken.pop()
    taken.append(area)
    if abs(off) > 0.01:
        print(f"label {ref} {s}: {off:+.2f} mm from the centre of the connector")
    return x, y, rot


missing, name_at = [], {}
for ref, s in NAMES.items():
    spot = beside(ref, s) if ref in PIN_NAMES else None if ref in ("J8", "J9", "R81") else place_near(s, *body(fps[ref]), 1.0, 6)
    if not spot and ref in ("J4", "J8", "J9", "R81"):
        spot = fixed(ref, s)
    if spot:
        if ref[0] == "J":
            spot = label(ref, s, spot)
        else:
            silk(s, spot[0], spot[1], 1.0, spot[2], True)
        name_at[ref] = spot
    else:
        missing.append(s)
x, y, _ = name_at["R81"]
silk("SOLDER R81 = ON", x, y + 1.45, 0.8)
cx, cy, _, hh = body(fps["R55"])
cx = POS["J15"][0]
print("front logo:", place_logo(cx, name_at["J15"][1] + 0.8, cy - hh))
# supply limits beside the Sabertooth connector: the range of its 5 V output, which the board is designed for
for s, y, size in (("IN 5V +/-3%", 77.0, 1.0), ("4.85-5.15V", 78.5, 1.0)):
    w, x = text_width(s, True) * size, 4.0
    area = (x, y - size * 0.6, x + w, y + size * 0.6)
    if free(area, 0.1):
        silk(s, x + w / 2, y, size, 0, True)
        taken[-1] = area
    else:
        missing.append(s)
spot = 25.3, 16.0       # free strip below TOF1 and SONAR1
area = (spot[0] - 10.6, spot[1] - 1.1, spot[0] + 10.6, spot[1] + 1.1)      # measured, box() is too wide for this text
if free(area):
    silk(SITE, *spot, 1.5, 0, True)
    taken[-1] = area
else:
    missing.append(SITE)
title = ("Motor", "and", "Sensor", "Control", f"v{D.BOARD_REV}")       # board name in the free area left of the MCU, one word per line
tx, ty, size, pitch = 30.3, 36.8, 1.8, 2.5
half, tall = max(text_width(s, True) for s in title) * size / 2 + 0.3, pitch * (len(title) - 1) / 2 + size * 0.6
area = tx - half, ty - tall, tx + half, ty + tall
if free(area):
    for i, s in enumerate(title):
        silk(s, tx, ty + pitch * (i - (len(title) - 1) / 2), size, 0, True)
        taken.pop()
    taken.append(area)
else:
    missing.append("board name")
for ref in sorted(fps, key=lambda r: (r[0] not in "UYF", r)):       # references: only where there is room
    if ref[0] in "HJ" or ref in ("SW1", "SW2"):
        continue
    spot = place_near(ref, *body(fps[ref]), 0.8, 0.8)
    if ref in ("C1", "C5", "C6"):       # a tight column beside the MCU: all the names on its left
        spot = POS[ref][0] - 2.7, POS[ref][1], 0
    if ref in ("R57", "R58"):       # beside the resistor, as for the other sensor LEDs
        spot = POS[ref][0] + 2.7, POS[ref][1], 0
    if ref == "D11":        # in the zone kept for the logo, between the LED and the robot's hand
        spot = POS[ref][0] + 0.6, POS[ref][1] + 1.55, 0
    if spot:
        t = fps[ref].Reference()
        style(t, 0.8, spot[2] - POS[ref][2]); t.SetPosition(V(*spot[:2])); t.SetVisible(True)
        t.SetKeepUpright(False)
        taken.append(box(ref, *spot[:2], 0.8, spot[2]))
    else:
        missing.append(ref)


def ruler(layer):
    """Scale on the four edges: millimetres on the front, inches (1/16) on the back.
    Seen from its own side, each one starts at the left or at the top corner."""
    back = layer == pcbnew.B_SilkS
    unit = 25.4 / 16 if back else 1.0
    steps = ((16, 1.8), (8, 1.6), (4, 1.35), (2, 1.1), (1, 0.8)) if back else ((10, 1.8), (5, 1.35), (1, 0.9))
    labels = {4: "in", 8: "1/2", 16: "1", 24: "1 1/2", 32: "2", 40: "2 1/2", 48: "3"} if back else \
        {5: "mm", **{k: str(k) for k in range(10, 100, 10)}}
    for length, horizontal, far in ((W, True, 0), (W, True, 1), (H, False, 0), (H, False, 1)):
        size = H if horizontal else W
        for i in range(1, int((length - 0.5) / unit) + 1):
            depth = next(d for k, d in steps if i % k == 0)
            if min(i * unit, length - i * unit) < 1.7:
                depth = min(depth, 0.75)        # the marks of two edges must not cross in the corner
            at = lambda d: (i * unit, abs(far * size - d))
            pts, mark = [at(0.3), at(depth)], at(2.45)
            if not horizontal:
                pts, mark = [p[::-1] for p in pts], mark[::-1]
            elif back:
                pts, mark = [(W - a, b) for a, b in pts], (W - mark[0], mark[1])
            seg(layer, *pts, 0.15)
            if i in labels and i * unit < length - 2:
                silk(labels[i], *mark, 0.8, 0 if horizontal else 90, False, layer)


ruler(pcbnew.F_SilkS)
ruler(pcbnew.B_SilkS)
print("silkscreen text without room:", missing or "none")

# ---- back: x is given as seen from the back. Logo and address, pin map, legal texts
BS = pcbnew.B_SilkS
back_pads = []
for fp in fps.values():
    for pad in fp.Pads():
        if pad.IsOnLayer(pcbnew.B_Mask):
            q = pad.GetBoundingBox()
            back_pads.append((W - q.GetRight() / 1e6 + OX, q.GetTop() / 1e6 - OY, W - q.GetLeft() / 1e6 + OX, q.GetBottom() / 1e6 - OY))


def back_free(what, x0, y0, x1, y1):
    if any(x0 < q[2] and q[0] < x1 and y0 < q[3] and q[1] < y1 for q in back_pads):
        print("back silkscreen over a pad:", what)


def back(s, x, y, size, bold=False, width=None, left=False):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s); t.SetLayer(BS); t.SetPosition(V(W - x, y)); t.SetMirrored(True)
    t.SetTextSize(Vrel(width or size * 0.9, size)); t.SetTextThickness(mm(max(0.15, size * (0.2 if bold else 0.16))))
    if left:
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
    board.Add(t)
    q = t.GetBoundingBox()
    x0, x1 = W - (q.GetRight() / 1e6 - OX), W - (q.GetLeft() / 1e6 - OX)
    back_free(s, x0, y - size / 2, x1, y + size / 2)
    return x1


LX, LY, LS = 25.8, 16.0, 1.2
logo(W - LX, LY, LS, BS)
back_free("logo", LX - LOGO["w"] * LS / 2, LY - LOGO["h"] * LS / 2, LX + LOGO["w"] * LS / 2, LY + LOGO["h"] * LS / 2)
back(SITE, 55.5, 15.0, 2.8, True)
back(f"{D.BOARD_NAME} v{D.BOARD_REV}", 55.5, 19.6, 1.2, True)


def pin_function(net, af):
    """Short text for the table: what the pin does, and the peripheral signal when it adds something"""
    for a, b in (("US_TRIG_A", "SONAR1/3 TRIG"), ("US_TRIG_B", "SONAR2/4 TRIG"), ("TOFF_", "TOF1/2 "), ("TOFR_", "TOF3/4 "),
                 ("LED_US", "LED SONAR"), ("LED_HB", "LED HEARTBEAT"), ("SAB_", "SABER "), ("JET_", "JETSON "), ("CAN_S", "CAN SILENT"),
                 ("ESTOP", "E-STOP MONITOR")):
        net = net.replace(a, b)
    if re.match(r"US\d", net):
        net = net.replace("US", "SONAR")
    return net.replace("_", " ") + ("" if af is None or af.startswith(("SYS", "RCC")) else "  " + af.replace("USART", "U").replace("_", " "))


ROWS, TX, TY, DX, DY = 18, 16.5, 31.4, 19.6, 1.42
back("PIN MAP  MCU pin : function", W / 2, 29.2, 1.0, True)
for i, (pin, (net, _, af, _)) in enumerate(PINMAP.items()):
    x, y = TX + DX * (i // ROWS), TY + DY * (i % ROWS)
    back(pin, x, y, 0.8, width=0.72, left=True)
    end = back(pin_function(net, af), x + 3.9, y, 0.8, width=0.62, left=True)
    if end > x + DX - 0.5:
        print("pin table: text too wide:", net, round(end - x, 1))
# test points, from the netlist; same columns as the pin map
TPS = {r: fps[r].Pads()[0].GetNetname() for r in sorted((r for r in fps if r.startswith("TP")), key=lambda r: int(r[2:]))}
MCU_PIN = {net: (pin, af) for pin, (net, _, af, _) in PINMAP.items()}
back("TEST POINTS  TX and RX as seen by the MCU", W / 2, 57.9, 1.0, True)
for i, (ref, net) in enumerate(TPS.items()):
    x, y = TX + DX * (i // 5), 59.6 + DY * (i % 5)
    s = net
    if net in MCU_PIN:
        pin, af = MCU_PIN[net]
        s = pin_function(net, None)
        s += ("" if s.split()[-1] in ("TX", "RX") or not af or "USART" not in af else " " + af.split("_")[-1]) + "  " + pin
    back(ref, x, y, 0.8, width=0.72, left=True)
    if back(s, x + 3.9, y, 0.8, width=0.62, left=True) > x + DX - 0.5:
        print("test points: text too wide:", s)
for i, t in enumerate(("Copyright 2026 Walter Lucetti (Myzhar)", "Licensed under CERN-OHL-P v2", D.BOARD_URL.replace("https://", ""))):
    back(t, 55.5, 22.0 + 1.7 * i, 1.0)
# Sabertooth DIP switches: the same table is in the README
DIP = (("OFF", "Serial mode, with switch 2"), ("OFF", "Serial mode, with switch 1"),
       ("OFF", "Battery protection  (ON: bench power supply)"), ("ON", "Packet Serial  (OFF: legacy simplified serial)"),
       ("ON", "Packet Serial address 128  (OFF: 129)"), ("OFF", "E-STOP ENABLED on A1/A2  (ON: E-STOP DOES NOT WORK)"))
back("SABERTOOTH 2x32 DIP SWITCHES", W / 2, 67.9, 1.0, True)
for i, (position, meaning) in enumerate(DIP):
    y, safety = 69.7 + 1.58 * i, i == 5
    for s, x, bold in ((str(i + 1), TX, True), (position, TX + 3.9, True), (meaning, TX + 8.5, safety)):
        if back(s, x, y, 0.9, bold, width=0.76, left=True) > W - TX:
            print("DIP switch table: text too wide:", s)

LIMITS = ("POWER INPUT J4: 5 V +/-3% (4.85 to 5.15 V). CUTS OFF ABOVE 5.95 V (5.76 to 6.26 V)",
          "CAN V+ (J7, J18 pin 1): PASSED THROUGH ONLY, 30 V, 1 A MAX. FUSE IT AT THE SOURCE")
for i, s in enumerate(LIMITS):
    if back(s, TX, 79.6 + 1.5 * i, 0.9, width=0.76, left=True) > W - TX:
        print("limits: text too wide:", s)

# ---- short tracks from the decoupling capacitors to their pins, drawn here so that the router cannot take a detour
def pad_at(name):
    ref, n = name.split(".")
    p = next(p for p in fps[ref].Pads() if p.GetNumber() == n)
    return p.GetPosition().x / 1e6 - OX, p.GetPosition().y / 1e6 - OY


(ax, ay), (bx, by) = pad_at("U1.28"), pad_at("U1.29")
join = ax + 1.05, (ay + by) / 2         # VREF+ and VDDA leave the MCU together
SHORT = [("+5V", 0.5, ["C32.1", "U3.5"]), ("+5V", 0.5, ["C33.1", "U4.5"]),
         ("+3V3", 0.35, ["C5.1", (pad_at("U1.1")[0], pad_at("C5.1")[1])]),
         ("+3V3A", 0.2, ["U1.28", (ax + 0.8, ay), join]), ("+3V3A", 0.2, ["U1.29", (bx + 0.8, by), join]),
         ("+3V3A", 0.35, [join, (join[0] + 0.5, join[1]), "C8.1"]), ("+3V3A", 0.35, [(join[0] + 0.5, join[1]), "C9.1", "C7.1"])]
for net, width, path in SHORT:
    path = [pad_at(p) if isinstance(p, str) else p for p in path]
    for a, b in zip(path, path[1:]):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(V(*a)); t.SetEnd(V(*b)); t.SetWidth(mm(width)); t.SetLayer(F); t.SetNet(nets[net]); t.SetLocked(True)
        board.Add(t)

# ---- ground: one via per SMD ground pad, down to the pour; route.py keeps the router off this net
pads = [(p, fp.GetReference()) for fp in fps.values() for p in fp.Pads()]
drills = []


def clear(x, y, r, net):
    """A circle of radius r keeps its distance from the pads of other nets and from the vias"""
    c = V(x, y)
    if min(x, y, W - x, H - y) < r + 0.5:
        return False
    for q, _ in pads:
        same = q.GetNetname() == net
        if q.GetEffectiveShape().Collide(c, mm(r + (0.05 if same else 0.2))):
            return False
    return all(math.hypot(x - a, y - b) > 2 * r + 0.2 for a, b in drills)


count = 0
for pad, ref in pads:
    if pad.GetNetname() != "GND" or pad.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
        continue
    px, py = pad.GetPosition().x / 1e6 - OX, pad.GetPosition().y / 1e6 - OY
    best = None
    for k in range(4, 21):
        for a in range(24):
            d, ang = 0.15 * k, math.radians(15 * a)
            x, y = px + d * math.cos(ang), py + d * math.sin(ang)
            cost = d
            if ref == "U1":        # under the MCU, away from the escaping tracks
                cost += 0.6 * (max(abs(x - POS["U1"][0]), abs(y - POS["U1"][1])) > 4.9)
            if best is not None and cost >= best[0]:
                continue
            if not clear(x, y, VIA / 2, "GND"):
                continue
            s = pcbnew.SHAPE_SEGMENT(V(px, py), V(x, y), mm(0.3))
            if any(q.GetNetname() != "GND" and q.GetEffectiveShape().Collide(s, mm(0.15)) for q, _ in pads):
                continue
            best = cost, x, y
    assert best, f"no room for a ground via at {ref}"
    _, x, y = best
    drills.append((x, y)); count += 1
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(V(x, y)); v.SetWidth(mm(VIA)); v.SetDrill(mm(DRILL)); v.SetLayerPair(F, B); v.SetNet(nets["GND"])
    board.Add(v)
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(V(px, py)); t.SetEnd(V(x, y)); t.SetWidth(mm(0.3)); t.SetLayer(F); t.SetNet(nets["GND"])
    board.Add(t)
print("ground vias:", count)

os.makedirs(BUILD, exist_ok=True)
out = os.path.join(BUILD, "unrouted.kicad_pcb")
board.SetFileName(out)
pcbnew.SaveBoard(out, board)
ok = pcbnew.ExportSpecctraDSN(board, os.path.join(BUILD, "board.dsn"))
print(f"{len(fps)} footprints, {len(nets)} nets, {W:g} x {H:g} mm, DSN {ok}")
