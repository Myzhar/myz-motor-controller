"""Board size, part positions and helpers shared by the PCB scripts."""
import json
import os

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
KICAD = os.path.join(HERE, "..", "hardware", "motor-sensor-control", "kicad")
BUILD = os.environ.get("PCB_BUILD") or os.path.join(HERE, "build")
FPLIB = "/usr/share/kicad/footprints"
W, H = 60.0, 60.0               # board size
LAYERS = 4                      # F.Cu, In1.Cu (ground plane), In2.Cu, B.Cu
OX, OY = 100.0, 60.0            # board origin on the KiCad page
mm = pcbnew.FromMM
TRACK, CLEARANCE, VIA, DRILL = 0.2, 0.15, 0.5, 0.3      # mm; within JLCPCB's 4-layer limits
F, B = pcbnew.F_Cu, pcbnew.B_Cu
G1, I2 = pcbnew.In1_Cu, pcbnew.In2_Cu       # ground plane; third signal layer
POS = json.load(open(os.environ.get("PCB_PLACEMENT") or os.path.join(HERE, "placement.json")))


def V(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


# Pad pairs whose track must be short: routed first, in this order, and locked; check_pcb.py prints their lengths
CRITICAL = ("Y1.1-U1.5 Y1.3-U1.6 C10.1-Y1.1 C11.1-Y1.3 C2.1-U1.16 C3.1-U1.32 C4.1-U1.48 C1.1-U1.64 C7.1-U1.29 C9.1-U1.29 C8.1-U1.28 C38.1-U1.28 "
            "C32.1-U3.5 C33.1-U4.5 C5.1-U1.1 C12.1-U1.7 C14.1-U2.3 C15.1-U2.2 C34.1-U5.3 C35.1-U5.5 C20.1-U6.5 C36.1-U7.1 D14.1-U7.1 R67.1-U7.11 "
            "R66.1-U7.5 D15.1-U7.5 C37.1-U7.12 D1.1-U7.15 C13.1-D1.1")
