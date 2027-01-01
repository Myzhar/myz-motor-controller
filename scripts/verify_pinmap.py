"""Check the v2.0 pin map against two independent ST sources.

1. pins64.json, built from ST's STM32_open_pin_data (STM32G474R(B-C-E)Tx.xml, same pinout as G473R).
2. The STM32G473 datasheet DS12712 in docs/datasheets/: pin table (FT/TT) and alternate function tables.
Run from the repo root: python3 scripts/verify_pinmap.py
"""
import json, re, sys, pathlib
import pdfplumber
here = pathlib.Path(__file__).parent
sys.path.insert(0, str(here))
from pinmap import PINMAP

P = json.load(open(here / "pins64.json"))
pdf = pdfplumber.open(here.parent / "docs/datasheets/STM32G473-datasheet-DS12712.pdf")
texts = [p.extract_text() or "" for p in pdf.pages]
fails = []

io = [k for k, v in P.items() if v["type"] == "I/O"]
if [p for p in io if p not in PINMAP]: fails.append(f"unassigned I/O: {[p for p in io if p not in PINMAP]}")
if [p for p in PINMAP if p not in io]: fails.append(f"not an LQFP64 I/O: {[p for p in PINMAP if p not in io]}")
nets = [v[0] for v in PINMAP.values()]
if len(set(nets)) != len(nets): fails.append("duplicate net name")

aft = {}
for i, t in enumerate(texts):
    if "Alternate function" in t[:400] and "Port" in t:
        for tb in pdf.pages[i].extract_tables():
            for row in tb:
                cells = [(c or "").replace("\n", "") for c in row]
                pins = [c for c in cells[:2] if re.fullmatch(r"P[A-G]\d+", c)]
                if pins: aft.setdefault(pins[0], set()).update(c for c in cells[2:] if c)
iot = {}
for t in texts:
    for m in re.finditer(r"\b(P[A-G]\d+)(?:-\S*)?\s+I/O\s+(\S+)", t):
        iot.setdefault(m.group(1), m.group(2))
for pg, t in zip(pdf.pages, texts):       # names split over two lines (PC14-OSC32_IN): only the table cells keep them whole
    if "OSC32_IN" in t and "I/O" in t:
        for row in (r for tb in pg.extract_tables() for r in tb):
            cells = [(c or "").replace("\n", "") for c in row]
            for k, c in enumerate(cells[:-2]):
                m = re.match(r"(P[A-G]\d+)-", c)
                if m and cells[k + 1] == "I/O": iot.setdefault(m.group(1), cells[k + 2])

for p, (net, func, af, ft) in PINMAP.items():
    if af and af not in P[p]["sig"]: fails.append(f"{p} {net}: {af} missing in ST pin data")
    if af and not af.startswith(("RCC", "SYS")) and af not in aft.get(p, set()):
        fails.append(f"{p} {net}: {af} missing in DS12712 AF table")
    if ft and not iot.get(p, "").startswith("FT"): fails.append(f"{p} {net} must be 5 V tolerant, is {iot.get(p)}")

inst = {}
for p, (net, func, af, ft) in PINMAP.items():
    m = af and re.match(r"(TIM\d+|USART\d|I2C\d)_", af)
    if m: inst.setdefault(m.group(1), set()).add(re.sub(r"\d", "", net.split("_")[0]))
fails += [f"{k} shared by {sorted(v)}" for k, v in inst.items() if len(v) > 1]

print(f"{len(PINMAP)} pins assigned, {sum(v[3] for v in PINMAP.values())} need 5 V tolerance")
print("RESULT:", "PASS" if not fails else "FAIL")
for f in fails: print(" -", f)
sys.exit(1 if fails else 0)
