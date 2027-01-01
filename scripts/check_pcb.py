"""Check the routed board against the schematic and the layout rules.

usage: python3 check_pcb.py [board.kicad_pcb]
1. every pad has the net the schematic gives it (netlist exported by kicad-cli, not design.py)
2. no open connection, no KiCad DRC error (the library check is left out: it depends on the local KiCad setup)
3. the narrowest track of each supply net, and the track length from the critical capacitors to their pins
"""
import collections
import heapq
import math
import os
import re
import subprocess
import sys
import tempfile

import pcbnew

import design as D
from placement_info import KICAD

pcb = sys.argv[1] if len(sys.argv) > 1 else os.path.join(KICAD, D.PROJECT + ".kicad_pcb")
board = pcbnew.LoadBoard(pcb)
tmp = tempfile.mkdtemp()
bad = 0

# ---- 1. nets
net_file = os.path.join(tmp, "sch.net")
subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadsexpr", "-o", net_file, os.path.join(KICAD, D.PROJECT + ".kicad_sch")],
               check=True, capture_output=True)
want = {}
for part in re.split(r'\(net \(code ', open(net_file).read())[1:]:
    name = re.search(r'\(name "([^"]*)"\)', part).group(1)
    for r, p in re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"', part):
        want[r, p] = name
have = collections.defaultdict(set)
for f in board.GetFootprints():
    for p in f.Pads():
        if p.GetNumber():
            have[f.GetReference(), p.GetNumber()].add(p.GetNetname())
for k in sorted(set(want) | set(have)):
    if have.get(k) != {want.get(k)} and not (k not in want and have[k] == {""}):
        bad += 1
        print("NET MISMATCH", k, "board:", have.get(k), "schematic:", want.get(k))
print(f"{len(have)} pads on the board, {len(want)} pins in the schematic, {len(set(want.values()))} nets")

# ---- 2. connections and DRC
rpt = os.path.join(tmp, "drc.rpt")
pcbnew.WriteDRCReport(board, rpt, pcbnew.EDA_UNITS_MILLIMETRES, True)
issues = collections.Counter(re.findall(r"^\[(\w+)\]", open(rpt).read(), re.M))
issues.pop("lib_footprint_issues", None)
print("DRC:", dict(issues) or "no issue")
bad += sum(issues.values())

# ---- 3. supply widths and critical distances
tracks = collections.defaultdict(list)
for t in board.GetTracks():
    tracks[t.GetNetname()].append(t)
for net in ("VIN", "VIN_F", "+5V", "+5V_EXT", "+5V_ENC", "+3V3", "+3V3_EXT", "+3V3A", "CAN_V+"):
    length = collections.Counter()
    for t in tracks[net]:
        if t.Type() == pcbnew.PCB_TRACE_T:
            length[t.GetWidth() / 1e6] += t.GetLength() / 1e6
    print(f"{net:9}", ", ".join(f"{w} mm: {l:.1f} mm long" for w, l in sorted(length.items())))


def distance(a, b):
    """shortest copper track length between two pads of one net (None: only through a pour)"""
    pads = [[p for f in board.GetFootprints() if f.GetReference() == r for p in f.Pads() if p.GetNumber() == n] for r, n in (a, b)]
    net = pads[0][0].GetNetname()
    assert net == pads[1][0].GetNetname(), (a, b)
    segs = [t for t in tracks[net] if t.Type() == pcbnew.PCB_TRACE_T]
    items = [(t, l) for t in tracks[net] if t.Type() == pcbnew.PCB_VIA_T for l in [None]] + [(p, None) for f in board.GetFootprints() for p in f.Pads() if p.GetNetname() == net]
    points = {}
    for t in segs:
        for q in (t.GetStart(), t.GetEnd()):
            points[q.x, q.y, t.GetLayer()] = []
    keys = list(points)
    for t in segs:           # every node on a segment, in order: also catches T junctions
        on = [k for k in keys if k[2] == t.GetLayer() and t.HitTest(pcbnew.VECTOR2I(k[0], k[1]))]
        s = t.GetStart()
        on.sort(key=lambda k: math.hypot(k[0] - s.x, k[1] - s.y))
        for p, q in zip(on, on[1:]):
            d = math.hypot(p[0] - q[0], p[1] - q[1])
            points[p].append((q, d)); points[q].append((p, d))
    for item, _ in items:    # a via or a pad joins what ends on it
        on = [k for k in keys if item.IsOnLayer(k[2]) and item.HitTest(pcbnew.VECTOR2I(k[0], k[1]))]
        for q in on[1:]:
            points[on[0]].append((q, 0)); points[q].append((on[0], 0))
    ends = [{k for k in keys for p in ps if p.IsOnLayer(k[2]) and p.HitTest(pcbnew.VECTOR2I(k[0], k[1]))} for ps in pads]
    best, heap = {}, [(0, k) for k in ends[0]]
    while heap:
        d, k = heapq.heappop(heap)
        if k in best:
            continue
        best[k] = d
        if k in ends[1]:
            return d / 1e6
        for q, e in points[k]:
            heapq.heappush(heap, (d + e, q))
    return None


CRITICAL = ("C2.1-U1.16 C3.1-U1.32 C4.1-U1.48 C1.1-U1.64 C5.1-U1.1 C7.1-U1.29 C9.1-U1.29 C8.1-U1.28 C38.1-U1.28 C12.1-U1.7 Y1.1-U1.5 Y1.3-U1.6 "
            "C10.1-Y1.1 C11.1-Y1.3 C36.1-U7.1 C13.1-U7.15 C37.1-U7.12 R67.1-U7.11 R66.1-U7.5 D15.1-U7.5 C14.1-U2.3 C15.1-U2.2 C20.1-U6.5 C32.1-U3.5 "
            "C33.1-U4.5 C34.1-U5.3 C35.1-U5.5")
print("track length to the critical pins, mm:")
for pair in CRITICAL.split():
    a, b = (tuple(x.split(".")) for x in pair.split("-"))
    d = distance(a, b)
    print(f"  {pair:14} {want[b]:16} {'open' if d is None else round(d, 1)}")
print("RESULT:", "FAIL" if bad else "PASS")
sys.exit(1 if bad else 0)
