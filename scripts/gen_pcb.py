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
from placement_info import B, BUILD, F, FPLIB, H, HERE, KICAD, LAYERS, OX, OY, POS, V, W, mm, TRACK, CLEARANCE, VIA, DRILL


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
board.SetCopperLayerCount(LAYERS)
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


# ---- outline; small corner radius, so the ruler starts at the corner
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
    """3 x 6 servo header: 6 channel rows (y) of S, +, - (x), pad number 3*row + col + 1"""
    f = pcbnew.FOOTPRINT(board)
    f.SetAttributes(pcbnew.FP_THROUGH_HOLE)
    for i in range(18):
        p = pcbnew.PAD(f)
        p.SetNumber(str(i + 1)); p.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
        p.SetShape(pcbnew.PAD_SHAPE_RECT if i == 0 else pcbnew.PAD_SHAPE_CIRCLE)
        p.SetSize(Vrel(1.7, 1.7)); p.SetDrillSize(Vrel(1, 1)); p.SetLayerSet(p.PTHMask())
        p.SetPos0(Vrel(2.54 * (i % 3), 2.54 * (i // 3))); p.SetPosition(Vrel(2.54 * (i % 3), 2.54 * (i // 3)))
        f.Add(p)
    for layer, m, w in ((pcbnew.F_SilkS, 1.33, 0.12), (pcbnew.F_Fab, 1.27, 0.1), (pcbnew.F_CrtYd, 1.27, 0.05)):
        x1, y1, x2, y2 = -m, -m, 5.08 + m, 12.7 + m
        for a, b, c, d in ((x1, y1, x2, y1), (x2, y1, x2, y2), (x2, y2, x1, y2), (x1, y2, x1, y1)):
            g = pcbnew.FP_SHAPE(f)
            g.SetShape(pcbnew.SHAPE_T_SEGMENT); g.SetLayer(layer); g.SetWidth(mm(w))
            g.SetStart0(Vrel(a, b)); g.SetEnd0(Vrel(c, d))
            f.Add(g); g.SetDrawCoord()
    return f


# Connectors on the two sides and their neighbours, the M3 holes: 0.3 to 0.5 mm apart, measured on the bodies and on a 6 mm screw head.
# Their courtyards lose the library's margin, in mm, so that KiCad checks the real sizes.
TIGHT = {"J2": 0.5, "J3": 0.5, "J7": 0.45, "J18": 0.45, "D1": 0.25, "D14": 0.25, "C36": 0.1, **{f"H{i}": 0.45 for i in range(1, 5)}, **{p["ref"]: 0.1 for p in D.PARTS if p["ref"].startswith("TP")}}


def tighten(fp, m):
    for g in fp.GraphicalItems():
        if g.GetLayer() not in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
            continue
        if g.GetShape() == pcbnew.SHAPE_T_CIRCLE:
            g.SetEnd0(Vrel(g.GetEnd0().x / 1e6 - m, g.GetEnd0().y / 1e6))
        else:
            box = [v / 1e6 for v in COURT[fp.GetReference()]]
            move = lambda q: Vrel(*(v + m * ((abs(v - lo) < 0.01) - (abs(v - hi) < 0.01)) for v, lo, hi in ((q.x / 1e6, box[0], box[2]), (q.y / 1e6, box[1], box[3]))))
            a, b = move(g.GetStart0()), move(g.GetEnd0())
            g.SetStart0(a); g.SetEnd0(b)
        g.SetDrawCoord()


COURT, fps = {}, {}
for p in D.PARTS:
    lib, name = p["fp"].split(":")
    fp = rc_header() if lib == "Carrier" else pcbnew.FootprintLoad(f"{KICAD if lib == 'MyzharBot' else FPLIB}/{lib}.pretty", name)
    fp.SetFPID(pcbnew.LIB_ID(lib, name)); fp.SetReference(p["ref"]); fp.SetValue(p["value"]); fp.SetPath(symbol_path(p))
    board.Add(fp)
    if p["ref"] in TIGHT:
        q = [v for g in fp.GraphicalItems() if g.GetLayer() == pcbnew.F_CrtYd for v in (g.GetStart0(), g.GetEnd0())]
        COURT[p["ref"]] = min(v.x for v in q), min(v.y for v in q), max(v.x for v in q), max(v.y for v in q)
        tighten(fp, TIGHT[p["ref"]])
    if p["ref"] in ("D1", "D14"):       # side by side at U7: their silkscreen outlines move in, to the body
        for s in fp.GraphicalItems():
            if s.GetLayer() == pcbnew.F_SilkS and isinstance(s, pcbnew.FP_SHAPE):
                for get, put in ((s.GetStart0, s.SetStart0), (s.GetEnd0, s.SetEnd0)):
                    put(Vrel(get().x / 1e6, max(-1.4, min(1.4, get().y / 1e6))))
                s.SetDrawCoord()
    x, y, rot = POS[p["ref"]]
    fp.SetPosition(V(x, y)); fp.SetOrientationDegrees(rot)
    if p["ref"].startswith("TP"):
        fp.Flip(V(x, y), False)          # on the back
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

# ---- silkscreen, front. The positions follow the parts; the texts next to them were laid out with the owner
silk_boxes = {F: [], B: []}     # (x0, y0, x1, y1, text): to report texts that run into each other


def style(t, size, rot, bold=False, narrow=1.0):
    t.SetTextSize(Vrel(size * 0.9 * narrow, size)); t.SetTextThickness(mm(max(0.08, size * (0.2 if bold else 0.16))))
    t.SetTextAngle(pcbnew.EDA_ANGLE(rot, pcbnew.DEGREES_T))


def silk(s, x, y, size=0.8, rot=0, bold=False, anchor="middle", narrow=1.0, back=False):
    """Text on the front; with back=True x is given as seen from the back. anchor: the point x, y is the start, middle or end of the text"""
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s); t.SetLayer(pcbnew.B_SilkS if back else pcbnew.F_SilkS); style(t, size, rot, bold, narrow)
    t.SetPosition(V(W - x if back else x, y)); t.SetMirrored(back); t.SetKeepUpright(False)
    t.SetHorizJustify({"start": pcbnew.GR_TEXT_H_ALIGN_LEFT, "middle": pcbnew.GR_TEXT_H_ALIGN_CENTER, "end": pcbnew.GR_TEXT_H_ALIGN_RIGHT}[anchor])
    board.Add(t)
    q = t.GetEffectiveTextShape().BBox()
    silk_boxes[B if back else F].append((q.GetLeft() / 1e6 - OX, q.GetTop() / 1e6 - OY, q.GetRight() / 1e6 - OX, q.GetBottom() / 1e6 - OY, s))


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
    w, h = LOGO["w"] * scale / 2, LOGO["h"] * scale / 2
    silk_boxes[B if layer == pcbnew.B_SilkS else F].append((x - w, y - h, x + w, y + h, "logo"))


SITE = "https://myzhar.tech"
ENC, TOF, SON = "B 5V A X G", "3V3 G SCL SDA INT XSH", "NC G ECH TRG 5V"
PIN_NAMES = {"J2": ENC, "J3": ENC, "J4": "5V G S1 S2 A1 A2", "J5": "G TX RX", "J6": "5V LOOP", "J7": "V+ H L G", "J18": "V+ H L G",
             "J8": "3V3 CLK G DIO RST SWO", **{f"J{i}": SON for i in range(10, 14)}, **{f"J{i}": TOF for i in range(14, 18)}}
NAMES = {"J2": "ENC1", "J3": "ENC2", "J4": "SABERTOOTH", "J5": "UART", "J6": "E-STOP", "J7": "CAN", "J18": "CAN", "J8": "SWD", "J9": "RC",
         **{f"J{9 + i}": f"SONAR{i}" for i in range(1, 5)}, **{f"J{13 + i}": f"TOF{i}" for i in range(1, 5)}}
TOP, BOTTOM, LEFT = ("J14", "J10", "J11", "J15"), ("J16", "J12", "J13", "J17"), ("J2", "J4", "J5", "J6")
LEFT_X, RC_X = 9.8, 50.75       # lines of the connector names on the left edge, and of J9


def body(ref):
    """Courtyard of a part: x0, y0, x1, y1"""
    xs, ys = [], []
    for g in fps[ref].GraphicalItems():
        if g.GetLayer() == pcbnew.F_CrtYd:
            b, h = g.GetBoundingBox(), g.GetWidth() // 2
            xs += [b.GetLeft() + h, b.GetRight() - h]; ys += [b.GetTop() + h, b.GetBottom() - h]
    return min(xs) / 1e6 - OX, min(ys) / 1e6 - OY, max(xs) / 1e6 - OX, max(ys) / 1e6 - OY


def pad_xy(ref, n):
    q = next(p for p in fps[ref].Pads() if p.GetNumber() == str(n)).GetPosition()
    return q.x / 1e6 - OX, q.y / 1e6 - OY


for ref, name in NAMES.items():
    s, (x0, y0, x1, y1) = f"{ref} {name}", body(ref)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if ref == "J8":
        silk(s, cx, y0 - 0.7, bold=True)
    elif ref in TOP:
        silk(s, cx, y1 + 2.95, bold=True)
    elif ref in BOTTOM:
        silk(s, cx, y0 - 2.95, bold=True)
    elif ref == "J5":           # top of the connector, clear of the J16 pin names
        silk(s, LEFT_X, y0 + 0.5, rot=90, bold=True, anchor="end")
    else:
        silk(s, {"J2": x1 + 2.5, "J3": x0 - 2.5, "J9": RC_X, "J7": x0 - 2.72, "J18": x0 - 2.72}.get(ref, LEFT_X), cy, rot=90, bold=True)
    for i, t in enumerate(PIN_NAMES.get(ref, "").split(), 1):       # upright across the row where the pitch is too small for the text
        x, y = pad_xy(ref, i)
        if ref in TOP or ref in BOTTOM:
            up = len(t) > 2
            d = 0.12 if up else 0.68
            if ref in TOP:
                silk(t, x, y1 + d, rot=90 if up else 0, anchor="end" if up else "middle", narrow=0.9)
            else:
                silk(t, x, y0 - d, rot=90 if up else 0, anchor="start" if up else "middle", narrow=0.9)
        elif ref == "J8":
            silk(t, x1 - 0.33, y, anchor="start", narrow=0.78)
        elif ref in LEFT:
            silk(t, x1 + 0.12, y, anchor="start", narrow=0.9)
        else:
            silk(t, x0 - 0.12, y, anchor="end", narrow=0.9)
x0, y0, x1, y1 = body("J9")
for i, s in enumerate("S+-"):
    silk(s, pad_xy("J9", i + 1)[0], y1 + 0.68, bold=True)
for ref, s, dx in (("SW2", "BOOT", -0.3), ("SW1", "RESET", 0.3)):
    x0, y0, x1, y1 = body(ref)
    silk(s, (x0 + x1) / 2 + dx, y1 + 0.78, bold=True, narrow=0.85)
x0, y0, x1, y1 = body("D5")
silk("HB", (x0 + x1) / 2, y0 - 0.58, bold=True)
x0, y0, x1, y1 = body("R81")
silk("CAN 120 T", x1 + 0.15, (y0 + y1) / 2, bold=True, anchor="start", narrow=0.9)
x0, y0, x1, y1 = body("D2")
silk("PWR", x0 - 0.2, (y0 + y1) / 2, bold=True, anchor="end", narrow=0.9)
silk(f"M.R.S.C v{D.BOARD_REV}", 23.15, 41.1, bold=True, narrow=0.9)
logo(39.25, 35.35, 3.5 / LOGO["h"], pcbnew.F_SilkS)
silk("MyzharBot", 39.5, 37.7, bold=True, narrow=0.85)

# ---- part references inside the parts, as large as the space between the pads allows. The connectors have theirs in the name
def rect_of(g):
    b = g.GetBoundingBox()
    return b.GetLeft() / 1e6 - OX, b.GetTop() / 1e6 - OY, b.GetRight() / 1e6 - OX, b.GetBottom() / 1e6 - OY


INSIDE = [p["ref"] for p in D.PARTS if not p["ref"].startswith(("J", "H", "TP"))]
for ref in INSIDE:          # the two short lines beside the small resistors and capacitors would cross the text
    if any(k in str(fps[ref].GetFPID().GetLibItemName()) for k in ("R_0603", "C_0603", "L_0603", "C_0805")):
        for g in [g for g in fps[ref].GraphicalItems() if g.GetLayer() == pcbnew.F_SilkS]:
            fps[ref].Remove(g)
bare = [rect_of(p) for fp in fps.values() for p in fp.Pads() if p.IsOnLayer(pcbnew.F_Mask)]
lines = [rect_of(g) for fp in fps.values() for g in fp.GraphicalItems() if g.GetLayer() == pcbnew.F_SilkS and isinstance(g, pcbnew.FP_SHAPE)
         and g.GetShape() == pcbnew.SHAPE_T_SEGMENT]
ref_sizes = {}
for ref in INSIDE:
    s, fp = "U1 STM32G474" if ref == "U1" else ref, fps[ref]
    fab = [rect_of(g) for g in fp.GraphicalItems() if g.GetLayer() == pcbnew.F_Fab and isinstance(g, pcbnew.FP_SHAPE)]
    x0, y0, x1, y1 = min(r[0] for r in fab), min(r[1] for r in fab), max(r[2] for r in fab), max(r[3] for r in fab)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    others = silk_boxes[F][:]
    near = lambda rs, m: [(r[0] - m, r[1] - m, r[2] + m, r[3] + m) for r in rs if r[0] < x1 + 1 and r[2] > x0 - 1 and r[1] < y1 + 1 and r[3] > y0 - 1]
    walls = near(bare, 0.04) + near(lines, 0.08) + near(others, 0.1)
    spots = sorted(((dx * 0.1, dy * 0.1) for dx in range(-20, 21) for dy in range(-20, 21) if abs(dx * 0.1) < (x1 - x0) / 2 and abs(dy * 0.1) < (y1 - y0) / 2),
                   key=lambda q: math.hypot(*q))
    t, best = pcbnew.PCB_TEXT(board), None
    t.SetText(s); t.SetLayer(pcbnew.F_SilkS); t.SetKeepUpright(False)
    for size in [k / 20 for k in range(22, 8, -1)]:
        for narrow in (1.0, 0.9, 0.8):
            for rot in (0, 90):
                style(t, size, rot, size >= 0.8, narrow); t.SetPosition(V(cx, cy))
                q = t.GetEffectiveTextShape().BBox()
                b = q.GetLeft() / 1e6 - OX, q.GetTop() / 1e6 - OY, q.GetRight() / 1e6 - OX, q.GetBottom() / 1e6 - OY
                ox, oy = cx - (b[0] + b[2]) / 2, cy - (b[1] + b[3]) / 2          # centre what is drawn, not the text's box
                for dx, dy in spots:
                    u, v = ox + dx, oy + dy
                    c = b[0] + u, b[1] + v, b[2] + u, b[3] + v
                    if c[2] - c[0] > max(x1 - x0, 1.35) or c[3] - c[1] > max(y1 - y0, 1.35):
                        break
                    if not any(c[0] < w[2] and c[2] > w[0] and c[1] < w[3] and c[3] > w[1] for w in walls):
                        best = size, rot, narrow, cx + u, cy + v
                        break
                if best:
                    break
            if best:
                break
        if best:
            break
    assert best, f"no room for the reference of {ref}"
    size, rot, narrow, x, y = best
    silk(s, x, y, size, rot, size >= 0.8, narrow=narrow)
    ref_sizes.setdefault(size, []).append(ref)
print("references inside the parts, by text height in mm:", {k: len(v) if len(v) > 12 else " ".join(v) for k, v in ref_sizes.items()})

# ---- silkscreen, back: x is given as seen from the back
BS = pcbnew.B_SilkS
text = lambda s, x, y, bold=False, anchor="start", size=0.8, narrow=0.86: silk(s, x, y, size, 0, bold, anchor, narrow, True)
logo(W - 14.9, 7.4, 1.0, BS)
text(SITE, 37.3, 4.3, True, "middle", 1.8, 0.95)
text(f"{D.BOARD_NAME} v{D.BOARD_REV}", 37.3, 6.75, True, "middle", 0.9)
for i, t in enumerate(("Copyright 2026 Walter Lucetti (Myzhar)", "Licensed under CERN-OHL-P v2", D.BOARD_URL.replace("https://", ""))):
    text(t, 37.3, 8.4 + 1.4 * i, anchor="middle")
# Sabertooth DIP switches: the same table is in the README
DIP = (("OFF", "Serial mode, with switch 2"), ("OFF", "Serial mode, with switch 1"), ("OFF", "Battery protection (ON: bench supply)"),
       ("ON", "Packet Serial (OFF: legacy serial)"), ("ON", "Packet Serial address 128 (OFF: 129)"), ("OFF", "E-STOP ENABLED (ON: E-STOP DOES NOT WORK)"))
TX = 4.6
text("SABERTOOTH 2x32 DIP SWITCHES", TX, 14.2, True, size=0.9)
for i, (position, meaning) in enumerate(DIP):
    y = 15.9 + 1.45 * i
    text(str(i + 1), TX, y, True); text(position, TX + 1.5, y, True); text(meaning, TX + 4.2, y, i == 5)
for y, t, bold in ((26.7, "POWER INPUT J4: 5 V +/-3% (4.85 to 5.15 V)", True), (28.15, "CUTS OFF ABOVE 5.95 V (5.76 to 6.26 V)", False),
                   (30.1, "CAN V+ (J7, J18 pin 1): PASSED THROUGH ONLY", True), (31.55, "30 V, 1 A MAX. FUSE IT AT THE SOURCE", False)):
    text(t, TX, y, bold)
# test points, each with its name beside it
TP_NAMES = {"SAB_S1": "SAB S1", "SAB_S2": "SAB S2", "JET_TX": "UART TX", "JET_RX": "UART RX", "US_TRIG_A": "TRIG 1/3", "US_TRIG_B": "TRIG 2/4",
            **{f"US{i}_ECHO": f"ECHO {i}" for i in range(1, 5)}}
tps = [r for r in fps if r.startswith("TP")]
text("TEST POINTS", min(W - POS[r][0] for r in tps) - 0.7, min(POS[r][1] for r in tps) - 2.0, True, size=0.9)
for r in tps:
    net = fps[r].Pads()[0].GetNetname()
    text(TP_NAMES.get(net, net.replace("_", " ")), W - POS[r][0] + 1.0, POS[r][1])
# pin names of the two headers in which a wrong plug is easiest
x0, y0, x1, y1 = body("J9")
for i, s in enumerate("S+-"):
    text(s, W - pad_xy("J9", i + 1)[0], y0 - 0.75, True, "middle")
for i in range(6):
    text(str(i + 1), W - x0 + 0.75, pad_xy("J9", 3 * i + 1)[1], True, "middle")
for i, s in enumerate(PIN_NAMES["J8"].split(), 1):
    x, y = pad_xy("J8", i)
    text(s, W - x - 1.1, y, anchor="end")
text("J8 SWD", W - pad_xy("J8", 1)[0], pad_xy("J8", 1)[1] - 1.55, True, "middle")


def pin_function(net):
    """Short text for the table: what the pin does"""
    for a, b in (("US_TRIG_A", "US1/3 TRIG"), ("US_TRIG_B", "US2/4 TRIG"), ("TOFF_", "TOF1/2 "), ("TOFR_", "TOF3/4 "), ("SAB_", "SABER "), ("JET_", "UART "),
                 ("CAN_S", "CAN SILENT"), ("ESTOP", "E-STOP MON"), ("LED_HB", "LED HB")):
        net = net.replace(a, b)
    return net.replace("_", " ")


PX, PY, DX, DY, ROWS = 11.0, 36.8, 11.25, 1.5, 13
text("PIN MAP  MCU pin : function", PX, PY - 1.9, True, size=0.9)
for i, pin in enumerate(sorted(PINMAP, key=lambda p: (p[:2], int(p[2:])))):
    x, y = PX + DX * (i // ROWS), PY + DY * (i % ROWS)
    text(pin, x, y, True, narrow=0.8); text(pin_function(PINMAP[pin][0]), x + 3.05, y, narrow=0.82)
# ruler in millimetres on the bottom edge, zero at the left corner
for i in range(1, int(W)):
    depth = 0.75 if i in (1, W - 1) else 1.8 if i % 10 == 0 else 1.35 if i % 5 == 0 else 0.9
    seg(BS, (W - i, H - 0.3), (W - i, H - depth), 0.15)
    if i % 10 == 0:
        text(str(i), i, H - 2.45, anchor="middle")
text("mm", 51.1, H - 2.45)
text("0", 0.08, H - 2.45)          # the board edges are the 0 and the 60 mm marks: their numbers sit 0.25 mm inside
text(f"{W:g}", W - 0.08, H - 2.45, anchor="end")
# ruler in inches on the top edge, in sixteenths, zero at the left corner
for i in range(1, int((W - 0.5) / 25.4 * 16) + 1):
    x = 25.4 / 16 * i
    depth = next(d for n, d in ((16, 1.8), (8, 1.5), (4, 1.2), (2, 0.95), (1, 0.7)) if i % n == 0)
    seg(BS, (W - x, 0.3), (W - x, depth), 0.15)
    if i % 16 == 0:
        text(str(i // 16), x, 2.45, anchor="middle")
text("in", 51.9, 2.45)
text("0", 0.08, 2.45)

# ---- texts that run into each other, into a pad without solder mask or over the edge
for side, mask in ((F, pcbnew.F_Mask), (B, pcbnew.B_Mask)):
    pads_ = []
    for ref, fp in fps.items():
        for p in fp.Pads():
            if p.IsOnLayer(mask):
                q = p.GetBoundingBox()
                pads_.append((q.GetLeft() / 1e6 - OX, q.GetTop() / 1e6 - OY, q.GetRight() / 1e6 - OX, q.GetBottom() / 1e6 - OY, f"{ref}.{p.GetNumber()}"))
    for i, a in enumerate(silk_boxes[side]):
        if min(a[0], a[1], W - a[2], H - a[3]) < 0.2:
            print("silkscreen over the edge:", a[4])
        for b in silk_boxes[side][i + 1:] + pads_:
            o = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
            if min(o) > 0.0:
                print(f"silkscreen {'front' if side == F else 'back'}: {a[4]!r} over {b[4]!r}, {o[0]:.2f} x {o[1]:.2f} mm")

# ---- short tracks from the decoupling capacitors to their pins, drawn here so that the router cannot take a detour
def pad_at(name):
    ref, n = name.split(".")
    p = next(p for p in fps[ref].Pads() if p.GetNumber() == n)
    return p.GetPosition().x / 1e6 - OX, p.GetPosition().y / 1e6 - OY


# the filtered supply: one straight track joins FB1, C38, C8, C9 and C7; VREF+ and VDDA leave the MCU together and join it at C9
(ax, ay), (bx, by) = pad_at("U1.28"), pad_at("U1.29")
join = ax + 1.0, (ay + by) / 2
SHORT = [("+5V", 0.5, ["C32.1", "U3.5"]), ("+5V", 0.5, ["C33.1", "U4.5"]),
         ("+3V3A", 0.2, ["U1.28", (ax + 0.8, ay), join]), ("+3V3A", 0.2, ["U1.29", (bx + 0.8, by), join]),
         ("+3V3A", 0.35, [join, (pad_at("C9.1")[0], join[1])]), ("+3V3A", 0.35, ["C7.1", "C9.1", "C8.1", "C38.1", "FB1.2"]),
         # the crystal's far pin: between the crystal and C11, before the ground vias take the gap
         ("OSC_OUT", 0.2, ["Y1.3", (30.4, 39.66), (30.4, 37.3), (29.9, 36.8), (29.05, 36.8), (28.75, 36.5), "U1.6"]), ("OSC_OUT", 0.2, ["C11.1", (30.4, 39.66)])]
for net, width, path in SHORT:
    path = [pad_at(p) if isinstance(p, str) else p for p in path]
    for a, b in zip(path, path[1:]):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(V(*a)); t.SetEnd(V(*b)); t.SetWidth(mm(width)); t.SetLayer(F); t.SetNet(nets[net]); t.SetLocked(True)
        board.Add(t)

# ---- ground: one via per SMD ground pad, down to the pour; route.py keeps the router off this net
pads = [(p, fp.GetReference()) for fp in fps.values() for p in fp.Pads()]
drills = []
locked = [t for t in board.GetTracks() if t.GetNetname() != "GND"]


def clear(x, y, r, net):
    """A circle of radius r keeps its distance from the pads of other nets and from the vias"""
    c = V(x, y)
    if min(x, y, W - x, H - y) < r + 0.5:
        return False
    for q, _ in pads:
        same = q.GetNetname() == net
        if q.GetEffectiveShape().Collide(c, mm(r + (0.03 if same else 0.16))):
            return False
    if any(t.GetEffectiveShape().Collide(c, mm(r + 0.16)) for t in locked):
        return False
    return all(math.hypot(x - a, y - b) > 2 * r + 0.2 for a, b in drills)


count = 0
for pad, ref in pads:
    if pad.GetNetname() != "GND" or pad.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
        continue
    px, py = pad.GetPosition().x / 1e6 - OX, pad.GetPosition().y / 1e6 - OY
    best, side = None, F if pad.IsOnLayer(F) else B
    for k in range(6, 31):
        if best:
            break
        for a in range(36):
            d, ang = 0.1 * k, math.radians(10 * a)
            x, y = px + d * math.cos(ang), py + d * math.sin(ang)
            cost = d
            if ref == "U1":        # under the MCU, away from the escaping tracks
                cost += 0.6 * (max(abs(x - POS["U1"][0]), abs(y - POS["U1"][1])) > 4.9)
            if best is not None and cost >= best[0]:
                continue
            if not clear(x, y, VIA / 2, "GND"):
                continue
            s = pcbnew.SHAPE_SEGMENT(V(px, py), V(x, y), mm(0.3))
            if any(q.GetNetname() != "GND" and q.IsOnLayer(side) and q.GetEffectiveShape().Collide(s, mm(0.15)) for q, _ in pads):
                continue
            if side == F and any(t.GetEffectiveShape().Collide(s, mm(0.16)) for t in locked):
                continue
            best = cost, x, y
    assert best, f"no room for a ground via at {ref}"
    _, x, y = best
    drills.append((x, y)); count += 1
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(V(x, y)); v.SetWidth(mm(VIA)); v.SetDrill(mm(DRILL)); v.SetLayerPair(F, B); v.SetNet(nets["GND"])
    board.Add(v)
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(V(px, py)); t.SetEnd(V(x, y)); t.SetWidth(mm(0.3)); t.SetLayer(side); t.SetNet(nets["GND"])
    board.Add(t)
print("ground vias:", count)

os.makedirs(BUILD, exist_ok=True)
out = os.path.join(BUILD, "unrouted.kicad_pcb")
board.SetFileName(out)
pcbnew.SaveBoard(out, board)
ok = pcbnew.ExportSpecctraDSN(board, os.path.join(BUILD, "board.dsn"))
print(f"{len(fps)} footprints, {len(nets)} nets, {W:g} x {H:g} mm, DSN {ok}")
