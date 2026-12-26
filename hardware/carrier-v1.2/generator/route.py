"""Add a power net class to the DSN, run Freerouting, import the SES into the board, pour GND, save."""
import re
import subprocess
import sys

import pcbnew
import design as D

mm = pcbnew.FromMM
POWER = sorted(D.NET_CLASS_POWER)

# 1. power class in the DSN
dsn = open("carrier.dsn").read()
m = re.search(r'\(class kicad_default ""(.*?)\(circuit', dsn, re.S)
names = m.group(1).split()
sig = [n for n in names if n not in POWER]
block = ('(class kicad_default "" ' + " ".join(sig) + "\n      (circuit")
dsn = dsn[:m.start()] + block + dsn[m.end():]
power_cls = ("    (class power " + " ".join(POWER) +
             "\n      (circuit\n        (use_via Via[0-1]_600:300_um)\n      )\n"
             "      (rule\n        (width 500)\n        (clearance 200.1)\n      )\n    )\n")
i = dsn.index("  (wiring")
j = dsn.rindex("  )", 0, i)          # end of (network ...)
dsn = dsn[:j] + power_cls + dsn[j:]
open("carrier_routing.dsn", "w").write(dsn)

# 2. Freerouting
r = subprocess.run(["xvfb-run", "-a", "java", "-jar", "/home/claude/ext/freerouting.jar",
                    "-de", "carrier_routing.dsn", "-do", "carrier.ses", "-mp", "40"],
                   capture_output=True, text=True, timeout=1500)
print(r.stdout[-1500:], r.stderr[-1500:])

# 3. import SES (parsed directly; ImportSpecctraSES needs the GUI board)
ses = open("carrier.ses").read()
res = re.search(r"\(resolution um (\d+)\)", ses)
scale = 1.0 / int(res.group(1)) / 1000.0     # SES units -> mm
board = pcbnew.LoadBoard("carrier_unrouted.kicad_pcb")
netmap = {n.GetNetname(): n for n in board.GetNetInfo().NetsByName().values()}
OX, OY = 100.0, 100.0


def P(x, y):
    # Specctra Y axis points up; KiCad's DSN export uses the board coordinates with Y negated
    return pcbnew.VECTOR2I(mm(float(x) * scale), mm(-float(y) * scale))


layer_id = {"F.Cu": pcbnew.F_Cu, "B.Cu": pcbnew.B_Cu}
ntracks = nvias = 0
for nm in re.finditer(r'\(net\s+("?)([^\s")]+)\1(.*?)\n\s{6}\)', ses, re.S):
    name, body = nm.group(2), nm.group(3)
    net = netmap[name]
    for w in re.finditer(r"\(wire\s*\(path (\S+) (\d+)((?:\s+-?\d+)+)\s*\)", body):
        lay, width, coords = w.group(1), int(w.group(2)), w.group(3).split()
        pts = [P(coords[k], coords[k + 1]) for k in range(0, len(coords), 2)]
        for a, b in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(a); t.SetEnd(b)
            t.SetWidth(mm(width * scale))
            t.SetLayer(layer_id[lay])
            t.SetNet(net)
            board.Add(t)
            ntracks += 1
    for v in re.finditer(r'\(via\s+"?([^"\s]+)"?\s+(-?\d+)\s+(-?\d+)', body):
        via = pcbnew.PCB_VIA(board)
        via.SetPosition(P(v.group(2), v.group(3)))
        via.SetWidth(mm(0.6)); via.SetDrill(mm(0.3))
        via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        via.SetNet(net)
        board.Add(via)
        nvias += 1
print("tracks", ntracks, "vias", nvias)

# solid connection for the module GND pad squeezed between tracks
for fp in board.GetFootprints():
    for p in fp.Pads():
        # module GND pad squeezed between tracks, and the J8/J9 GND pins hemmed in by the LOG routing
        if (fp.GetReference(), p.GetNumber()) in {("U1", "A2"), ("U1", "B2"), ("U1", "C2"), ("U1", "D2"), ("J8", "3"), ("J9", "3"), ("J10", "3"), ("J10", "6"), ("J10", "9"), ("J10", "12")}:
            p.SetZoneConnection(pcbnew.ZONE_CONNECTION_FULL)

# 4. GND pours on both layers
for lay in (pcbnew.F_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(board)
    z.SetLayer(lay)
    z.SetNet(netmap["GND"])
    z.SetLocalClearance(mm(0.3))
    z.SetMinThickness(mm(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(mm(0.3))
    z.SetThermalReliefSpokeWidth(mm(0.4))
    ol = z.Outline()
    ol.NewOutline()
    for x, y in ((0.5, 0.5), (D.BOARD_W - 0.5, 0.5), (D.BOARD_W - 0.5, D.BOARD_H - 0.5), (0.5, D.BOARD_H - 0.5)):
        ol.Append(mm(OX + x), mm(OY + y))
    board.Add(z)
pcbnew.ZONE_FILLER(board).Fill(board.Zones())
pcbnew.SaveBoard("carrier.kicad_pcb", board)
pcbnew.WriteDRCReport(board, "drc.rpt", pcbnew.EDA_UNITS_MILLIMETRES, True)
print(open("drc.rpt").read()[-2500:])
