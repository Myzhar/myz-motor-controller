"""JLCPCB BOM + CPL including through-hole parts (for the 'everything soldered' quote).

Run after export.py. Positions use the same convention as kicad-cli pos export
(page X, Y negated). Mid X/Y is the pad-bounding-box centre (body centre), which is
what JLCPCB expects for THT parts. The WeAct socket footprint U1 holds two 2x12
female headers, so it becomes two placements: U1A (top row pair) and U1B.
"""
import csv

import pcbnew

OUT = "out"
THT = {  # ref prefix/ref -> (comment, footprint, LCSC)
    "J2": ("B5B-XH-A(LF)(SN)", "XH-5P-2.50mm-vertical", "C157991"),
    "J3": ("B5B-XH-A(LF)(SN)", "XH-5P-2.50mm-vertical", "C157991"),
    "J4": ("B4B-XH-A(LF)(SN)", "XH-4P-2.50mm-vertical", "C144395"),
    "J5": ("B3B-XH-A(LF)(SN)", "XH-3P-2.50mm-vertical", "C144394"),
    "J6": ("B2B-XH-A(LF)(SN)", "XH-2P-2.50mm-vertical", "C158012"),
    "J7": ("Header 1x6 2.54mm", "PinHeader-1x6-P2.54mm", "C37208"),
    "J8": ("Header 1x3 2.54mm", "PinHeader-1x3-P2.54mm", "C49257"),
    "J9": ("Header 1x3 2.54mm", "PinHeader-1x3-P2.54mm", "C49257"),
    "JP1": ("Header 1x3 2.54mm", "PinHeader-1x3-P2.54mm", "C49257"),
    "J10": ("Header 3x4 2.54mm", "PinHeader-3x4-P2.54mm", "C6723878"),
    "U1A": ("Female header 2x12 2.54mm 8.5mm", "FemaleHeader-2x12-P2.54mm", "C2897413"),
    "U1B": ("Female header 2x12 2.54mm 8.5mm", "FemaleHeader-2x12-P2.54mm", "C2897413"),
}

b = pcbnew.LoadBoard("carrier.kicad_pcb")
cpl = []
for f in b.GetFootprints():
    ref = f.GetReference()
    pads = [(pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)) for p in f.Pads()]
    rot = f.GetOrientationDegrees() % 360
    if ref == "U1":
        ymid = sum(y for _, y in pads) / len(pads)
        for sub, sel in (("U1A", lambda y: y < ymid), ("U1B", lambda y: y >= ymid)):
            pp = [(x, y) for x, y in pads if sel(y)]
            assert len(pp) == 24, (sub, len(pp))
            cpl.append((sub, pp, rot))
    elif ref in THT:
        cpl.append((ref, pads, rot))

assert {c[0] for c in cpl} == set(THT), set(THT) - {c[0] for c in cpl}

smd_cpl = list(csv.reader(open(f"{OUT}/carrier_cpl_jlcpcb.csv")))
with open(f"{OUT}/carrier_cpl_jlcpcb_all.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    for row in smd_cpl:
        w.writerow(row)
    for ref, pp, rot in sorted(cpl):
        xs, ys = [p[0] for p in pp], [p[1] for p in pp]
        cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        if THT[ref][1].startswith("PinHeader"):
            rot = (rot + 90) % 360  # JLCPCB pin header model lies along X at 0 deg, KiCad along Y
        w.writerow([ref, f"{cx:.4f}mm", f"{-cy:.4f}mm", "Top", f"{rot:.1f}"])

groups = {}
for ref, (cmt, fp, lcsc) in THT.items():
    groups.setdefault((cmt, fp, lcsc), []).append(ref)
smd_bom = list(csv.reader(open(f"{OUT}/carrier_bom_jlcpcb.csv")))
with open(f"{OUT}/carrier_bom_jlcpcb_all.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    for row in smd_bom:
        w.writerow(row)
    for (cmt, fp, lcsc), refs in sorted(groups.items(), key=lambda kv: kv[1][0]):
        w.writerow([cmt, ",".join(sorted(refs)), fp, lcsc])
print(open(f"{OUT}/carrier_bom_jlcpcb_all.csv").read())
print(open(f"{OUT}/carrier_cpl_jlcpcb_all.csv").read())
