"""Build carrier_unrouted.kicad_pcb from design.py and export a Specctra DSN for Freerouting."""
import pcbnew
import design as D

FPLIB = "/usr/share/kicad/footprints"
OX, OY = 100.0, 100.0           # board origin on the KiCad page
mm = pcbnew.FromMM


def V(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


def Vrel(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


board = pcbnew.BOARD()
ds = board.GetDesignSettings()
nc = ds.m_NetSettings.m_DefaultNetClass
nc.SetTrackWidth(mm(0.3))
nc.SetClearance(mm(0.2))
nc.SetViaDiameter(mm(0.6))
nc.SetViaDrill(mm(0.3))
ds.m_MinClearance = mm(0.2)
ds.m_TrackMinWidth = mm(0.2)
ds.m_ViasMinSize = mm(0.6)
ds.m_MinThroughDrill = mm(0.3)
ds.m_CopperEdgeClearance = mm(0.4)

nets = {}


def net(name):
    if name not in nets:
        n = pcbnew.NETINFO_ITEM(board, name)
        board.Add(n)
        nets[name] = n
    return nets[name]


def silk_text(s, x, y, size=1.0, layer=pcbnew.F_SilkS, rot=0, bold=False, just=None, width=None):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetPosition(V(x, y))
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(mm(width or size), mm(size)))
    t.SetTextThickness(mm(max(0.16, size * (0.2 if bold else 0.15))))
    t.SetTextAngleDegrees(rot)
    if layer == pcbnew.B_SilkS:
        t.SetMirrored(True)
    if just == "left":
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
    elif just == "right":
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_RIGHT)
    board.Add(t)


def line(layer, x1, y1, x2, y2, w=0.12, parent=None, rel=False):
    s = pcbnew.PCB_SHAPE(parent or board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetLayer(layer)
    s.SetWidth(mm(w))
    if rel:
        s.SetStart(Vrel(x1, y1)); s.SetEnd(Vrel(x2, y2))
    else:
        s.SetStart(V(x1, y1)); s.SetEnd(V(x2, y2))
    (parent or board).Add(s)
    return s


def rect(layer, x1, y1, x2, y2, w=0.12):
    for a, b, c, d in ((x1, y1, x2, y1), (x2, y1, x2, y2), (x2, y2, x1, y2), (x1, y2, x1, y1)):
        line(layer, a, b, c, d, w)


# ------------------------------------------------------------------ outline (rounded corners)
R = 2.0
W, H = D.BOARD_W, D.BOARD_H
for a, b, c, d in ((R, 0, W - R, 0), (W, R, W, H - R), (W - R, H, R, H), (0, H - R, 0, R)):
    line(pcbnew.Edge_Cuts, a, b, c, d, 0.1)
for cx, cy, sx, sy in ((R, R, 0, R), (W - R, R, W - R, 0), (W - R, H - R, W, H - R), (R, H - R, R, H)):
    arc = pcbnew.PCB_SHAPE(board)
    arc.SetShape(pcbnew.SHAPE_T_ARC)
    arc.SetLayer(pcbnew.Edge_Cuts)
    arc.SetWidth(mm(0.1))
    arc.SetCenter(V(cx, cy))
    arc.SetStart(V(sx, sy))
    arc.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(90, pcbnew.DEGREES_T))
    board.Add(arc)

# ------------------------------------------------------------------ WeAct module socket footprint
mod = pcbnew.FOOTPRINT(board)
mod.SetFPID(pcbnew.LIB_ID("Carrier", "WeAct_G473_Mini_Socket"))
mod.SetReference(D.MODULE_REF)
mod.SetValue("WeAct STM32G473CEU6 Mini")
mod.SetPosition(V(D.MOD_X, D.MOD_Y))
mod.SetAttributes(pcbnew.FP_THROUGH_HOLE)
board.Add(mod)
for name, sig, x, y in D.module_pads():
    p = pcbnew.PAD(mod)
    p.SetNumber(name)
    p.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
    p.SetShape(pcbnew.PAD_SHAPE_RECT if name in ("A1", "D1") else pcbnew.PAD_SHAPE_CIRCLE)
    p.SetSize(pcbnew.VECTOR2I(mm(1.7), mm(1.7)))
    p.SetDrillSize(pcbnew.VECTOR2I(mm(1.0), mm(1.0)))
    p.SetLayerSet(p.PTHMask())
    mod.Add(p)
    p.SetPos0(Vrel(x - D.MOD_X, y - D.MOD_Y))
    p.SetPosition(V(x, y))
    n = D.MODULE_NETS.get(sig)
    if n:
        p.SetNet(net(n))
# module outline on silk + fab; courtyard only around the two header strips
# (the module PCB sits ~8.5 mm above the carrier, so SMD parts may live underneath)
def fp_seg(layer, a, b, c, d, w):
    g = pcbnew.FP_SHAPE(mod)
    g.SetShape(pcbnew.SHAPE_T_SEGMENT)
    g.SetLayer(layer)
    g.SetWidth(mm(w))
    g.SetStart0(Vrel(a, b)); g.SetEnd0(Vrel(c, d))
    mod.Add(g)
    g.SetDrawCoord()


def fp_rect(layer, x1, y1, x2, y2, w):
    for a, b, c, d in ((x1, y1, x2, y1), (x2, y1, x2, y2), (x2, y2, x1, y2), (x1, y2, x1, y1)):
        fp_seg(layer, a, b, c, d, w)


fp_rect(pcbnew.F_SilkS, 0, 0, D.MOD_W, D.MOD_H, 0.15)
fp_rect(pcbnew.F_Fab, 0, 0, D.MOD_W, D.MOD_H, 0.1)
x1, x2 = D.COL0 - 1.1, D.COL0 + 11 * D.PITCH + 1.1
fp_rect(pcbnew.F_CrtYd, x1, D.ROW_Y["A"] - 1.1, x2, D.ROW_Y["B"] + 1.1, 0.05)
fp_rect(pcbnew.F_CrtYd, x1, D.ROW_Y["C"] - 1.1, x2, D.ROW_Y["D"] + 1.1, 0.05)
mod.Reference().SetVisible(False)
mod.Value().SetVisible(False)

# ------------------------------------------------------------------ library footprints
def rc_header(name):
    """3 x 4 servo header: 4 channel rows (y) of S, +, - (x), pad number 3*row + col + 1."""
    f = pcbnew.FOOTPRINT(board)
    f.SetAttributes(pcbnew.FP_THROUGH_HOLE)
    for r in range(4):
        for c in range(3):
            p = pcbnew.PAD(f)
            num = 3 * r + c + 1
            p.SetNumber(str(num))
            p.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
            p.SetShape(pcbnew.PAD_SHAPE_RECT if num == 1 else pcbnew.PAD_SHAPE_CIRCLE)
            p.SetSize(pcbnew.VECTOR2I(mm(1.7), mm(1.7)))
            p.SetDrillSize(pcbnew.VECTOR2I(mm(1.0), mm(1.0)))
            p.SetLayerSet(p.PTHMask())
            p.SetPos0(Vrel(2.54 * c, 2.54 * r))
            p.SetPosition(Vrel(2.54 * c, 2.54 * r))
            f.Add(p)
    for layer, m, w in ((pcbnew.F_SilkS, 1.33, 0.12), (pcbnew.F_Fab, 1.27, 0.1), (pcbnew.F_CrtYd, 1.8, 0.05)):
        x1, y1, x2, y2 = -m, -m, 5.08 + m, 7.62 + m
        for a, b, c2, d in ((x1, y1, x2, y1), (x2, y1, x2, y2), (x2, y2, x1, y2), (x1, y2, x1, y1)):
            g = pcbnew.FP_SHAPE(f)
            g.SetShape(pcbnew.SHAPE_T_SEGMENT)
            g.SetLayer(layer)
            g.SetWidth(mm(w))
            g.SetStart0(Vrel(a, b)); g.SetEnd0(Vrel(c2, d))
            f.Add(g)
            g.SetDrawCoord()
    return f


for prt in D.PARTS:
    lib, name = prt["fp"].split(":")
    fp = rc_header(name) if lib == "Carrier" else pcbnew.FootprintLoad(f"{FPLIB}/{lib}.pretty", name)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    fp.SetReference(prt["ref"])
    fp.SetValue(prt["value"])
    board.Add(fp)
    x, y, rot = prt["pos"]
    fp.SetPosition(V(x, y))
    fp.SetOrientationDegrees(rot)
    for p in fp.Pads():
        n = prt["pins"].get(p.GetNumber())
        if n:
            p.SetNet(net(n))
    ref = fp.Reference()
    if prt["smd"]:
        # reference designators on the front silk, next to each part (visible with the module removed)
        r = prt["ref"]
        num = int(r[1:])
        if r[0] == "R" and num <= 8:
            lx, ly, la = x, 21.75, 0          # gap between the R row and the C row
        elif r[0] == "C" and 4 <= num <= 11:
            lx, ly, la = x, 26.3, 0           # below the filter caps
        elif r in ("R9", "R10", "R11", "R12"):
            lx, ly, la = x, 31.3, 0
        elif r in ("D2", "R15"):
            lx, ly, la = 63.5, y, 90
        elif r in ("D1", "C1", "C2"):
            lx, ly, la = 6.4, y, 90
        elif r == "C3":
            lx, ly, la = 41.6, y, 0
        elif r in ("R16", "R17", "R18", "R19"):
            lx, ly, la = None, None, 0        # one shared label "R16-R19" below the column
        elif r == "U2":
            lx, ly, la = 62.6, 30.9, 0
        elif r == "C12":
            lx, ly, la = 62.4, 19.0, 0
        else:                                 # R13, R14
            lx, ly, la = x, 41.3, 0
        ref.SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8)))
        ref.SetTextThickness(mm(0.16))
        if lx is None:
            ref.SetVisible(False)
        else:
            ref.SetPosition(V(lx, ly))
            ref.SetTextAngle(pcbnew.EDA_ANGLE(la - rot, pcbnew.DEGREES_T))  # angle is relative to the footprint
            ref.SetVisible(True)
    elif prt["ref"].startswith("H"):
        ref.SetVisible(False)
    else:
        ref.SetVisible(False)
    fp.Value().SetVisible(False)

# ------------------------------------------------------------------ silkscreen legends (front)
S = 0.8
for txt, x, y in (("B", 12.0, 42.5), ("5V", 14.5, 42.5), ("A", 17.0, 42.5), ("X", 19.5, 42.5), ("G", 22.0, 42.5),
                  ("B", 28.0, 42.5), ("5V", 30.5, 42.5), ("A", 33.0, 42.5), ("X", 35.5, 42.5), ("G", 38.0, 42.5),
                  ("STOP", 46.0, 42.5), ("G", 48.5, 42.5),
                  ("5V", 12.5, 10.2), ("G", 15.0, 10.2), ("S1", 17.5, 10.2), ("S2", 20.0, 10.2),
                  ("G", 27.5, 10.2), ("TX", 30.0, 10.2), ("RX", 32.5, 10.2)):
    silk_text(txt, x, y, S)
for txt, i in (("3V3", 0), ("G", 1), ("B13", 2), ("B14", 3), ("C4", 4), ("B9", 5)):
    silk_text(txt, 39.0 + 2.54 * i, 7.7, 0.8, width=0.62)
for txt, i in (("SWO", 0), ("RST", 1), ("G", 2)):
    silk_text(txt, 48.6 + 2.54 * i, 35.95, 0.8, width=0.6)
for txt, i in (("TX", 0), ("RX", 1), ("G", 2)):
    silk_text(txt, 53.5 + 2.54 * i, 44.55, 0.8)
silk_text("LOG", 56.04, 48.6, 0.9, bold=True)
silk_text("PWR", 65.0, 8.3, 0.8, bold=True)
silk_text("SWO", 4.6, 33.5, 0.8, just="left")
silk_text("IDX2", 4.6, 38.58, 0.8, just="left")
silk_text("JP1", 3.0, 31.35, 0.9, bold=True)
silk_text("1-2 SWO", 1.0, 40.9, 0.8, just="left")
silk_text("2-3 IDX2", 1.0, 42.1, 0.8, just="left")
silk_text("R16-R19", 57.9, 31.0, 0.8)
silk_text("ENC1", 17.0, 40.6, 1.0, bold=True)
silk_text("ENC2", 33.0, 40.6, 1.0, bold=True)
silk_text("E-STOP", 47.3, 40.95, 1.0, bold=True)
silk_text("SABERTOOTH", 16.25, 1.6, 1.0, bold=True)
silk_text("JETSON", 30.0, 1.6, 1.0, bold=True)
silk_text("AUX", 45.35, 1.9, 1.0, bold=True)
silk_text("DEBUG", 51.14, 31.85, 0.9, bold=True)
silk_text("USB-C", 6.6, 15.5, 0.8, rot=90)
silk_text("SWD", 45.6, 33.0, 0.8, rot=90)
silk_text("Motor IO Carrier", 53.4, 14.0, 1.2, bold=True)
silk_text("v1.2  WeAct G473", 53.4, 16.2, 0.9)
# RC receiver input
silk_text("RC IN", 51.14, 17.95, 0.9, bold=True)
for txt, i in (("S", 0), ("+", 1), ("-", 2)):
    silk_text(txt, 48.6 + 2.54 * i, 19.35, 0.8)
for i in range(4):
    silk_text(str(i + 1), 46.55, 21.6 + 2.54 * i, 0.8)

# MyzharBot logo (front silk), polygons from logo_polys.json (made by make_logo.py)
import json
LOGO_C = (61.3, 36.2)
LS = 0.7  # logo scale
logo = json.load(open("logo_polys.json"))
n_logo = 0
for pg in logo["polys"]:
    ps = pcbnew.SHAPE_POLY_SET()
    ps.NewOutline()
    for x, y in pg["outline"]:
        v = V(LOGO_C[0] + LS * x, LOGO_C[1] + LS * y); ps.Append(v.x, v.y)
    for h in pg["holes"]:
        hi = ps.NewHole(0)
        for x, y in h:
            v = V(LOGO_C[0] + LS * x, LOGO_C[1] + LS * y); ps.Append(v.x, v.y, 0, hi)
    ps.Fracture(pcbnew.SHAPE_POLY_SET.PM_FAST)
    for oi in range(ps.OutlineCount()):
        one = pcbnew.SHAPE_POLY_SET()
        one.AddOutline(ps.Outline(oi))
        sh = pcbnew.PCB_SHAPE(board)
        sh.SetShape(pcbnew.SHAPE_T_POLY)
        sh.SetPolyShape(one)
        sh.SetFilled(True)
        sh.SetWidth(0)
        sh.SetLayer(pcbnew.F_SilkS)
        board.Add(sh)
        n_logo += 1
print("logo polygons", n_logo, "size", round(LS * logo["w"], 2), "x", round(LS * logo["h"], 2), "mm")

# back side: full legends for soldering
for txt, x, y in (("ENC1: B 5V A X G", 17.0, 42.0), ("ENC2: B 5V A X G", 33.0, 42.0), ("E-STOP: IN G", 47.3, 42.0),
                  ("SABERTOOTH: 5V 0V S1 S2", 14.6, 10.2), ("JETSON: G TX RX", 31.0, 10.2),
                  ("AUX: 3V3 G B13 B14 C4 B9", 45.35, 8.5), ("DEBUG: SWO RST G", 51.14, 35.95),
                  ("LOG: TX RX G", 56.04, 44.55),
                  ("RC: S + -", 51.14, 19.35),
                  ("Motor IO Carrier v1.2", 58.5, 31.9)):
    silk_text(txt, x, y, 0.8, layer=pcbnew.B_SilkS)

# back side: pin map table inside the module footprint (free on the rear).
# Positions are given as seen from the back (xb), board x = BOARD_W - xb.
PINMAP = [
    [("PB6", "ENC1 A  TIM4 CH1"), ("PB7", "ENC1 B  TIM4 CH2"), ("PA8", "ENC1 X  TIM4 ETR"),
     ("PB4", "ENC2 A  TIM3 CH1"), ("PB5", "ENC2 B  TIM3 CH2"), ("PC11", "ENC2 X  JP1 SWO"),
     ("PB3", "SWO / ENC2 X"), ("PC10", "E-STOP  pull-up"), ("PC4", "AUX  5V tol"),
     ("PA3", "RC1  TIM2 CH4"), ("PA1", "RC2  TIM2 CH2")],
    [("PA2", "SABER S1  U2 TX"), ("PA15", "SABER S2  U2 RX"), ("PA9", "JETSON TX  U1"),
     ("PA10", "JETSON RX  U1"), ("PB10", "LOG TX  U3"), ("PB11", "LOG RX  U3"),
     ("PB13", "AUX  3V3 only"), ("PB14", "AUX  3V3 only"), ("PB9", "AUX  5V tol"),
     ("PA0", "RC3  TIM2 CH1"), ("PB2", "RC4  TIM5 CH1")],
]
TB_X0, TB_Y0, TB_DY, COL_W, FN_DX = 25.6, 18.7, 1.45, 14.2, 4.0
bw = lambda xb: D.BOARD_W - xb
silk_text("PIN MAP  MCU pin : function", bw(TB_X0 + COL_W), 17.25, 0.8, layer=pcbnew.B_SilkS, bold=True)
for ci, col in enumerate(PINMAP):
    for ri, (pin, fn) in enumerate(col):
        xb, y = TB_X0 + ci * COL_W, TB_Y0 + ri * TB_DY
        silk_text(pin, bw(xb), y, 0.8, layer=pcbnew.B_SilkS, just="left", width=0.72)
        silk_text(fn, bw(xb + FN_DX), y, 0.8, layer=pcbnew.B_SilkS, just="left", width=0.62)

board.SetFileName("carrier_unrouted.kicad_pcb")
pcbnew.SaveBoard("carrier_unrouted.kicad_pcb", board)
ok = pcbnew.ExportSpecctraDSN(board, "carrier.dsn")
print("saved, dsn", ok, "nets", len(nets), "footprints", len(board.GetFootprints()))
