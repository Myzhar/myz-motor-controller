"""Compare the schematic netlist exported by kicad-cli with design.py (and the MCU pin map)."""
import re, subprocess, sys, tempfile, os
import design as D
from pinmap import PINMAP

sch = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hardware", "motor-sensor-control", "kicad", f"{D.PROJECT}.kicad_sch")
net_file = tempfile.mktemp(suffix=".net")
subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadsexpr", "-o", net_file, sch],
               check=True, capture_output=True)
t = open(net_file).read()
got, split = {}, 0
for m in re.finditer(r'\(net \(code "?\d+"?\) \(name "([^"]+)"\)(.*?)\)\s*(?=\(net |\)\s*\)\s*$)', t, re.S):
    name = m.group(1).split("/")[-1]      # a local label's net is "/sheet/NET"
    nodes = {f"{r}.{p}" for r, p in re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"', m.group(2))}
    if not name.startswith(("unconnected-", "Net-(")):
        if name in got:      # the same name on two sheets, not joined: a label that should be global
            print("SPLIT NET", name)
            split += 1
        got[name] = got.get(name, set()) | nodes
# expected, with MCU pins as numbers
sym = open("/usr/share/kicad/symbols/MCU_ST_STM32G4.kicad_sym").read()
i = sym.index('\n  (symbol "STM32G474R_B-C-E_Tx"'); j = sym.index('\n  (symbol "', i + 5)
num_of = {}
for name, num in re.findall(r'\(name "([^"]+)".*?\(number "(\d+)"', sym[i:j], re.S):
    num_of.setdefault(name, []).append(num)
exp = {}
for p in D.PARTS:
    for pin, net in p["pins"].items():
        if not net:
            continue
        for n in (num_of[pin] if p["ref"] == "U1" else [pin]):
            exp.setdefault(net, set()).add(f"{p['ref']}.{n}")
bad = split
for net in sorted(set(exp) | set(got)):
    if exp.get(net) != got.get(net):
        bad += 1
        print("MISMATCH", net, "missing:", sorted(exp.get(net, set()) - got.get(net, set())),
              "extra:", sorted(got.get(net, set()) - exp.get(net, set())))
mcu_ok = all(f"U1.{num_of[p][0]}" in got.get(v[0], set()) for p, v in PINMAP.items())
print(f"{len(got)} nets in the schematic, {len(exp)} expected; MCU pin map applied: {mcu_ok}")
print("RESULT:", "PASS" if not bad and mcu_ok else "FAIL")
sys.exit(1 if bad or not mcu_ok else 0)
