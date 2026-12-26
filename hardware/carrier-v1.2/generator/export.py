"""Gerbers, drill, JLCPCB BOM + CPL (SMD only), STEP, previews, zip."""
import csv
import os
import shutil
import subprocess
import zipfile

import design as D

LCSC = {("330", "R"): "C23138", ("100", "R"): "C22775", ("10k", "R"): "C25804",
        ("100pF", "C"): "C14858", ("100nF", "C"): "C14663", ("10uF", "C"): "C15850",
        ("B5819W", "D"): "C8598",
        ("1k", "R"): "C21190", ("RED", "D"): "C2286",
        ("100k", "R"): "C25803", ("74LVC125A", "U"): "C6057"}
FP_NAME = {"R": "0603", "C": "0603", "C0805": "0805", "D": "SOD-123", "LED": "0603", "U": "SOIC-14"}

out = "out"
shutil.rmtree(out, ignore_errors=True)
os.makedirs(f"{out}/gerber")


def run(*a):
    r = subprocess.run(["kicad-cli", *a], capture_output=True, text=True)
    if r.returncode:
        print(r.stdout, r.stderr)
    return r


run("pcb", "export", "gerbers", "--layers",
    "F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts",
    "--subtract-soldermask", "-o", f"{out}/gerber/", "carrier.kicad_pcb")
run("pcb", "export", "drill", "--format", "excellon", "--excellon-separate-th", "--generate-map",
    "--map-format", "gerberx2", "-o", f"{out}/gerber/", "carrier.kicad_pcb")
run("pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "front", "--smd-only",
    "-o", f"{out}/pos_raw.csv", "carrier.kicad_pcb")
run("pcb", "export", "step", "--subst-models", "-f", "-o", f"{out}/carrier_board.step", "carrier.kicad_pcb")

with zipfile.ZipFile(f"{out}/carrier_gerbers_jlcpcb.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(os.listdir(f"{out}/gerber")):
        z.write(f"{out}/gerber/{f}", f)

# CPL for JLCPCB
smd = {p["ref"]: p for p in D.PARTS if p["smd"]}
rows = list(csv.DictReader(open(f"{out}/pos_raw.csv")))
with open(f"{out}/carrier_cpl_jlcpcb.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
    for r in rows:
        if r["Ref"] in smd:
            rot = float(r["Rot"])
            if r["Package"].startswith("SOIC"):
                # JLCPCB SOIC model at 0 deg lies along X with pin 1 bottom left; KiCad along Y, pin 1 top left
                rot = (rot + 270) % 360
            w.writerow([r["Ref"], f'{float(r["PosX"]):.4f}mm', f'{float(r["PosY"]):.4f}mm', "Top",
                        f'{rot:.1f}'])
placed = {r["Ref"] for r in rows}
assert placed >= set(smd), f"missing in pos: {set(smd) - placed}"

# BOM for JLCPCB (assembled SMD parts) and full BOM (incl. hand-soldered parts)
groups = {}
for p in D.PARTS:
    if not p["smd"]:
        continue
    kind = p["ref"].rstrip("0123456789")
    fpkey = "C0805" if p["fp"].endswith("0805_2012Metric") else ("LED" if "LED_0603" in p["fp"] else kind)
    key = (p["value"], kind)
    groups.setdefault(key, {"refs": [], "fp": FP_NAME[fpkey]})["refs"].append(p["ref"])
with open(f"{out}/carrier_bom_jlcpcb.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
    for (val, kind), g in sorted(groups.items()):
        w.writerow([val, ",".join(sorted(g["refs"], key=lambda r: int(r[1:]))), g["fp"], LCSC[(val, kind)]])

with open(f"{out}/carrier_bom_full.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Ref", "Value", "Footprint", "Assembly", "Part", "Description"])
    w.writerow([D.MODULE_REF, "WeAct STM32G473CEU6 Mini", "2x 2x12 female header 2.54 mm", "hand-solder",
                "2x 2x12 2.54 mm female header, 8.5 mm", D.MODULE_DESC])
    for p in D.PARTS:
        if p["ref"].startswith("H"):
            continue
        kind = p["ref"].rstrip("0123456789")
        part = LCSC.get((p["value"], kind), p.get("mpn", ""))
        w.writerow([p["ref"], p["value"], p["fp"].split(":")[1], "JLCPCB SMT" if p["smd"] else "hand-solder",
                    part, p["desc"]])
    w.writerow(["JP1 shunt", "jumper", "2.54 mm shunt", "hand", "2.54 mm jumper cap", "Default on pins 1-2 (PC11, keeps SWO)"])
print(sorted(os.listdir(out)), sorted(os.listdir(f"{out}/gerber")))
