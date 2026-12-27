"""Board size, part positions and helpers shared by the PCB scripts."""
import json
import os

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
KICAD = os.path.join(HERE, "..", "hardware", "motor-sensor-control", "kicad")
BUILD = os.environ.get("PCB_BUILD") or os.path.join(HERE, "build")
FPLIB = "/usr/share/kicad/footprints"
W, H = 90.0, 90.0               # board size
RULER = 3.2                     # silkscreen strip along the edges, kept free for the rulers
OX, OY = 100.0, 60.0            # board origin on the KiCad page
mm = pcbnew.FromMM
TRACK, CLEARANCE, VIA, DRILL = 0.2, 0.15, 0.5, 0.3      # mm; within JLCPCB's 2-layer limits
F, B = pcbnew.F_Cu, pcbnew.B_Cu
POS = json.load(open(os.environ.get("PCB_PLACEMENT") or os.path.join(HERE, "placement.json")))


def V(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))
