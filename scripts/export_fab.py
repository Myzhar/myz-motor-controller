"""Manufacturing files for JLCPCB: Gerbers and drill (zip), BOM, placement file, full BOM and STEP.

usage: python3 export_fab.py [board.kicad_pcb] [output folder]
Only the SMD parts are in the assembly files; the JST PA connectors and the pin headers are soldered by hand, and R81 stays empty (full BOM).
"""
import csv
import os
import re
import subprocess
import sys
import tempfile
import zipfile

import pcbnew

import design as D
from placement_info import KICAD

pcb = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(KICAD, D.PROJECT + ".kicad_pcb"))
out = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else os.path.join(KICAD, "..", "manufacturing"))
os.makedirs(out, exist_ok=True)
tmp = tempfile.mkdtemp()

# JLCPCB places a part by its own drawing, which can be turned against KiCad's: degrees to add, by footprint.
# From the correction table of the kicad-jlcpcb-tools plugin and JLCPCB's naming rule (pin 1 bottom left: 270, bottom right: 180).
# CONFIRM every part with a pin 1 or a polarity in the placement preview before ordering, SOT-23-5 above all: there the drawing depends on the part.
TURN = {"LQFP-64": 270, "HTSSOP-16": 270, "SOIC-8": 270, "SOT-223": 180, "SOT-23-5": 180, "SOT-23": 180}


def turn(fp):
    name = fp.split(":")[1]
    for k in sorted(TURN, key=len, reverse=True):
        if name == k or name.startswith((k + "_", k + "-")):
            return TURN[k]
    return 0


def run(*a):
    subprocess.run(["kicad-cli", "pcb", "export", *a], capture_output=True, text=True, check=True)


# ---- Gerbers and drill
layers = "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts"
run("gerbers", "--layers", layers, "--subtract-soldermask", "-o", tmp + "/", pcb)
run("drill", "--format", "excellon", "--excellon-separate-th", "-o", tmp + "/", pcb)
files = sorted(f for f in os.listdir(tmp))
assert len(files) >= len(layers.split(",")) + 2, files
with zipfile.ZipFile(f"{out}/{D.PROJECT}_gerbers.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for f in files:
        z.write(os.path.join(tmp, f), f)
run("step", "--subst-models", "-f", "-o", f"{out}/{D.PROJECT}_board.step", pcb)

# ---- placement: the centre of the pads, in the page coordinates the Gerbers use (Y up)
board = pcbnew.LoadBoard(pcb)
order = lambda ref: (re.match(r"\D+", ref).group(), int(re.search(r"\d+", ref).group()))
smd = {p["ref"]: p for p in D.PARTS if p["smd"] and p["fitted"]}
assert all(p["lcsc"] for p in smd.values()), [r for r, p in smd.items() if not p["lcsc"]]
found = {f.GetReference(): f for f in board.GetFootprints()}
assert set(smd) <= set(found), set(smd) - set(found)
with open(f"{out}/{D.PROJECT}_cpl.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
    for ref in sorted(smd, key=order):
        f = found[ref]
        assert f.GetLayer() == pcbnew.F_Cu, ref
        x, y = f.GetPosition().x / 1e6, -f.GetPosition().y / 1e6
        w.writerow([ref, f"{x:.4f}mm", f"{y:.4f}mm", "Top", f"{(f.GetOrientationDegrees() + turn(smd[ref]['fp'])) % 360:.0f}"])

# ---- BOMs
groups = {}
for ref, p in smd.items():
    value = "Tact switch" if p["value"] in ("RESET", "BOOT") else p["mpn"] if ref[0] == "J" else p["value"]      # not the name on the board
    groups.setdefault((p["lcsc"], value, p["fp"].split(":")[1]), []).append(ref)
with open(f"{out}/{D.PROJECT}_bom.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
    for (lcsc, value, fp), refs in sorted(groups.items(), key=lambda g: order(g[1][0])):
        w.writerow([value, ",".join(sorted(refs, key=order)), fp, lcsc])
with open(f"{out}/{D.PROJECT}_bom_full.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["Ref", "Value", "Footprint", "Assembly", "MPN", "LCSC", "Description"])
    for p in sorted(D.PARTS, key=lambda p: order(p["ref"])):
        if not p["ref"].startswith(("TP", "H")):
            w.writerow([p["ref"], p["value"], p["fp"].split(":")[1], "not fitted" if not p["fitted"] else "JLCPCB" if p["smd"] else "by hand", p["mpn"], p["lcsc"], p["desc"]])
print(f"{len(smd)} placed parts, {len(groups)} BOM lines, {len(files)} fabrication files in {out}")
