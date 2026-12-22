"""Independent checks: module pinout vs WeAct silkscreen, FT + AF vs ST datasheet, PCB nets vs schematic."""
import re
import subprocess

import pcbnew
import pdfplumber
import design as D

fails = []

# 1. WeAct silkscreen labels (board-shape PDF): label lines in left-to-right order per row
words = re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">([^<]+)</word>',
                   open("/home/claude/ext/bbox.html").read())
pads = {}
for x0, y0, x1, y1, w in words:
    m = re.fullmatch(r"PAP([12])(\d+)", w)
    if m:
        pads[(int(m.group(1)), int(m.group(2)))] = ((float(x0) + float(x1)) / 2, (float(y0) + float(y1)) / 2)
# pad pins left-to-right per row, from coordinates
rows_by_y = {}
for (hdr, pin), (x, y) in pads.items():
    rows_by_y.setdefault(round(y), []).append((x, hdr, pin))
rows = [sorted(v) for _, v in sorted(rows_by_y.items())]
assert len(rows) == 4 and all(len(r) == 12 for r in rows), "pad rows not found"
# expected header pin -> signal, transcribed from WeAct schematic P1/P2
P1 = {1: "VCC", 2: "VCC", 3: "GND", 4: "GND", 5: "PB12", 6: "PB13", 7: "PB14", 8: "PB15", 9: "PC6", 10: "PA8",
      11: "PA9", 12: "PA10", 13: "PA11", 14: "PA12", 15: "PA15", 16: "PC10", 17: "PC11", 18: "PB3", 19: "PB4",
      20: "PB5", 21: "PB6", 22: "PB7", 23: "PB8_BOOT0", 24: "PB9"}
P2 = {1: "3V3", 2: "3V3", 3: "GND", 4: "GND", 5: "PB10", 6: "PB11", 7: "PB2", 8: "VREF+", 9: "PB0", 10: "PB1",
      11: "PA7", 12: "PC4", 13: "PA5", 14: "PA6", 15: "PA3", 16: "PA4", 17: "PA1", 18: "PA2", 19: "NRST",
      20: "PA0", 21: "PC14", 22: "PC15", 23: "VB", 24: "PC13"}
for row_name, row in zip("ABCD", rows):
    got = [(P1 if hdr == 1 else P2)[pin] for _, hdr, pin in row]
    if got != D.MODULE_ROWS[row_name]:
        fails.append(f"row {row_name}: design {D.MODULE_ROWS[row_name]} vs WeAct pads {got}")
# WeAct silkscreen is vector strokes in the PDF: compared visually with the drawing and the user's photo

# 2. FT and AF from ST DS12288
pdf = pdfplumber.open("/home/claude/ext/g474/Doc/STM32G474xE_DS12288.pdf")
txt = "\n".join(pdf.pages[i].extract_text() or "" for i in range(56, 72))
io = {m.group(1): m.group(2) for m in re.finditer(r"\b(P[ABC]\d+)(?:-\S*)?\s+I/O\s+(\S+)", txt)}
for pin in D.FT_REQUIRED:
    if not io.get(pin, "").startswith("FT"):
        fails.append(f"{pin} is {io.get(pin)} (not 5 V tolerant)")
af = {}
for i in range(72, 79):
    for tb in pdf.pages[i].extract_tables():
        for row in tb:
            cells = [(c or "").replace("\n", "") for c in row]
            pins = [c for c in cells[:2] if re.fullmatch(r"P[A-G]\d+", c)]
            if pins:
                af[pins[0]] = {c for c in cells[2:] if c}
NEED = {"PB6": "TIM4_CH1", "PB7": "TIM4_CH2", "PA8": "TIM4_ETR", "PB4": "TIM3_CH1", "PB5": "TIM3_CH2",
        "PB3": "TIM3_ETR", "PA2": "USART2_TX", "PA15": "USART2_RX", "PA9": "USART1_TX", "PA10": "USART1_RX",
        "PB10": "USART3_TX", "PB11": "USART3_RX",
        "PA3": "TIM2_CH4", "PA1": "TIM2_CH2", "PA0": "TIM2_CH1", "PB2": "TIM5_CH1"}
if "LPUART1_RX" not in af.get("PA3", set()):
    fails.append("PA3 has no LPUART1_RX (SBUS/iBUS on RC1)")
for pin, fn in NEED.items():
    if fn not in af.get(pin, set()):
        fails.append(f"{pin} has no {fn}")
if not any("TRACESWO" in a for a in af.get("PB3", set())):
    fails.append("PB3 has no TRACESWO")
print("5 V inputs:", {p: io[p] for p in D.FT_REQUIRED})

# 3. PCB pad nets == schematic netlist
subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadsexpr", "-o", "sch.net",
                "carrier.kicad_sch"], capture_output=True)
t = open("sch.net").read()
sch = {}
for blk in t.split("(net (code")[1:]:
    name = re.search(r'\(name "([^"]+)"', blk).group(1).lstrip("/")
    if name.startswith("unconnected"):
        continue
    for ref, pin in re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"', blk):
        sch[(ref, pin)] = name
board = pcbnew.LoadBoard("carrier.kicad_pcb")
pcb = {}
for fp in board.GetFootprints():
    for p in fp.Pads():
        if p.GetNetname():
            pcb[(fp.GetReference(), p.GetNumber())] = p.GetNetname()
if sch != pcb:
    diff = {k: (sch.get(k), pcb.get(k)) for k in set(sch) | set(pcb) if sch.get(k) != pcb.get(k)}
    fails.append(f"schematic vs PCB differ: {diff}")
print("pads checked schematic vs PCB:", len(pcb))
bb = board.GetBoardEdgesBoundingBox()
print("board size mm:", round(pcbnew.ToMM(bb.GetWidth()), 2), "x", round(pcbnew.ToMM(bb.GetHeight()), 2))

print("\nRESULT:", "PASS" if not fails else "FAIL")
for f in fails:
    print(" -", f)
