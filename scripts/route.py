"""Route build/unrouted.kicad_pcb with Freerouting, pour the copper zones and write the final board.

usage: python3 route.py <freerouting.jar> [passes] [open]     (2.1.0, needs Java 21); "-" imports the existing build/board.ses
The router stops when at most `open` connections are left (default 0), or after `passes` passes at its best result.
"""
import json
import math
import os
import re
import subprocess
import sys

import pcbnew

import design as D
from placement_info import BUILD, F, B, G1, I2, H, HERE, KICAD, V, W, mm, CLEARANCE, DRILL, TRACK, VIA

# net class: (track width in um, nets)
CLASSES = {"power": (500, ["VIN", "VIN_F", "+5V", "+5V_EXT", "CAN_V+"]), "supply": (350, ["+3V3", "+3V3_EXT", "+5V_ENC", "+3V3A"]),
           "ground": (300, ["GND"])}     # not routed: vias from gen_pcb.py join it to the plane, In1.Cu
ses_file = os.path.join(BUILD, "board.ses")


def run_router(jar, passes, target):
    dsn = open(os.path.join(BUILD, "board.dsn")).read()
    m = re.search(r'\(class kicad_default ""(.*?)\(circuit', dsn, re.S)
    names = m.group(1).split()
    special = {n for _, ns in CLASSES.values() for n in ns}
    assert special <= {n.strip('"') for n in names}, special - {n.strip('"') for n in names}
    dsn = dsn[:m.start(1)] + " " + " ".join(n for n in names if n.strip('"') not in special) + "\n      " + dsn[m.end(1):]
    i = dsn.rindex("  )", 0, dsn.index("  (wiring"))
    for c, (width, ns) in CLASSES.items():
        block = (f"    (class {c} {' '.join(ns)}\n      (circuit\n        (use_via Via[0-3]_500:300_um)\n      )\n"
                 f"      (rule\n        (width {width})\n        (clearance 150.1)\n      )\n    )\n")
        dsn = dsn[:i] + block + dsn[i:]
        i += len(block)
    dsn, k = re.subn(r"(\(layer In1\.Cu\s+\(type )signal", r"\1power", dsn)
    assert k == 1
    i = dsn.index("  (wiring")
    dsn = dsn[:i] + dsn[i:].replace("(type route)", "(type protect)")
    open(os.path.join(BUILD, "routing.dsn"), "w").write(dsn)
    if os.path.exists(ses_file):
        os.remove(ses_file)
    # -da: no usage statistics sent; -mt 1: the multi-threaded optimizer can break clearances
    subprocess.run(["java", "-Xmx1200m", "-cp", os.path.abspath(jar), os.path.join(HERE, "RouterStop.java"), str(target), str(passes), "-de", "routing.dsn", "-do", "board.ses", "--router.job_timeout=00:30:00",
                    "-mt", "1", "--router.optimizer.enabled=false", "-inc", "ground", "-da", "--gui.enabled=false"], cwd=BUILD, check=True, stdout=open(os.path.join(BUILD, "router.log"), "w"),
                   stderr=subprocess.STDOUT)


if sys.argv[1] != "-":
    run_router(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 60, sys.argv[3] if len(sys.argv) > 3 else 0)

# ---- import the session (ImportSpecctraSES needs the GUI)
board = pcbnew.LoadBoard(os.path.join(BUILD, "unrouted.kicad_pcb"))
nets = {n.GetNetname(): n for n in board.GetNetInfo().NetsByName().values()}
ses = open(ses_file).read()
scale = 1.0 / int(re.search(r"\(resolution um (\d+)\)", ses).group(1)) / 1000.0


def P(x, y):
    return pcbnew.VECTOR2I(mm(float(x) * scale), mm(-float(y) * scale))


def add_via(pos, net):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pos); v.SetWidth(mm(VIA)); v.SetDrill(mm(DRILL)); v.SetLayerPair(F, B); v.SetNet(net)
    board.Add(v)


tracks = vias = 0
body = ses[ses.index("(network_out"):]
for part in re.split(r"\n\s*\(net\s+", body)[1:]:
    name = re.match(r'"([^"]+)"|(\S+)', part)
    net = nets[name.group(1) or name.group(2)]
    if net.GetNetname() == "GND" and "(session closed" not in ses:
        continue        # already on the board (close.cpp writes only the ground tracks it added)
    for w in re.finditer(r"\(path (\S+) (\d+)((?:\s+-?[\d.]+)+)\s*\)", part):
        c = w.group(3).split()
        pts = [P(c[k], c[k + 1]) for k in range(0, len(c), 2)]
        for a, b in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(a); t.SetEnd(b); t.SetWidth(mm(int(w.group(2)) * scale))
            t.SetLayer({"F.Cu": F, "In2.Cu": I2, "B.Cu": B}[w.group(1)]); t.SetNet(net)
            board.Add(t); tracks += 1
    for v in re.finditer(r'\(via\s+(?:"[^"]+"|\S+)\s+(-?[\d.]+)\s+(-?[\d.]+)', part):
        add_via(P(v.group(1), v.group(2)), net); vias += 1


# ---- copper zones
def zone(net, layer, pts, prio, solid=False):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer); z.SetNet(nets[net]); z.SetAssignedPriority(prio)
    z.SetLocalClearance(mm(0.2)); z.SetMinThickness(mm(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if solid else pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(mm(0.25)); z.SetThermalReliefSpokeWidth(mm(0.35))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.Outline().NewOutline()
    for x, y in pts:
        q = V(x, y); z.Outline().Append(q.x, q.y)
    board.Add(z)


def rect(x0, y0, x1, y1):
    return (x0, y0), (x1, y0), (x1, y1), (x0, y1)


# In1.Cu is the ground plane, without tracks; the other layers get a pour in the space the tracks leave
for layer in (F, G1, I2, B):
    zone("GND", layer, rect(0.5, 0.5, W - 0.5, H - 0.5), 0)
# U7: RTN copper for heat, on both sides. It is not GND (see the design notes)
# the corner at pin 9 (GND) stays out of it, or the pin and its via would be cut off from the ground pour
u7 = board.FindFootprintByReference("U7")
corner = []
for x, y in ((-3.6, -3.8), (3.6, -3.8), (3.6, 1.9), (2.2, 1.9), (2.2, 3.8), (-3.6, 3.8)):
    a, o, zero = u7.GetOrientation().AsRadians(), u7.GetPosition(), V(0, 0)
    corner.append(((o.x - zero.x) / 1e6 + x * math.cos(a) + y * math.sin(a), (o.y - zero.y) / 1e6 + y * math.cos(a) - x * math.sin(a)))
for layer in (F, B):
    zone("/power/EF_RTN", layer, corner, 5, True)
filler = pcbnew.ZONE_FILLER(board)
filler.Fill(board.Zones())

# ---- stitching vias: join the GND pours to the plane wherever both outer layers are free
def segment(q, a, b):
    dx, dy = b.x - a.x, b.y - a.y
    n = dx * dx + dy * dy
    t = max(0.0, min(1.0, ((q.x - a.x) * dx + (q.y - a.y) * dy) / n)) if n else 0.0
    return math.hypot(q.x - a.x - t * dx, q.y - a.y - t * dy)


def free(q):
    """a ground via at q keeps its clearance to everything else, on all the layers"""
    for t in board.GetTracks():
        via = t.Type() == pcbnew.PCB_VIA_T
        d = segment(q, t.GetStart(), t.GetEnd())
        if t.GetNetname() != "GND" and d < mm(VIA / 2 + CLEARANCE + 0.01) + t.GetWidth() / 2 or via and d < mm(0.75):
            return False
    for p in items:
        if isinstance(p, pcbnew.PAD) and p.GetEffectivePolygon().Collide(q, mm(VIA / 2 + 0.26)):       # ground pads too: no via in a pad
            return False
    return not any(z.Outline().Collide(q, mm(VIA / 2 + 0.2)) for z in board.Zones() if z.GetNetname() != "GND")



gnd = [z for z in board.Zones() if z.GetNetname() == "GND"]
items = [t for t in board.GetTracks()] + [p for f in board.GetFootprints() for p in f.Pads()]
stitched = []
step, need = 4.0, mm(VIA / 2 + 0.2)
holes = [t.GetPosition() for t in board.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
for i in range(int(W / step)):
    for j in range(int(H / step)):
        best = None
        for di in range(-3, 4):
            for dj in range(-3, 4):
                q = V((i + .5) * step + di * .4, (j + .5) * step + dj * .4)
                if all(z.GetLayer() not in (F, B) or z.HitTestFilledArea(z.GetLayer(), q, 0) and
                       not z.GetFilledPolysList(z.GetLayer()).CollideEdge(q, None, need) for z in gnd) and free(q):
                    c = di * di + dj * dj
                    if best is None or c < best[0]:
                        best = c, q
        if best and all(math.hypot(best[1].x - s.x, best[1].y - s.y) > mm(2.5) for s in stitched) and \
                all(math.hypot(best[1].x - s.x, best[1].y - s.y) > mm(1.0) for s in holes):
            add_via(best[1], nets["GND"]); stitched.append(best[1])
filler.Fill(board.Zones())


# ---- join the pour pieces that are still separate, then give the starved pads a solid connection
def pieces():
    """GND copper as groups of connected (zone, outline) pairs, the largest first (the one with the plane)"""
    parts, through = [], [(v.GetPosition(), v) for v in board.GetTracks() if v.Type() == pcbnew.PCB_VIA_T and v.GetNetname() == "GND"]
    through += [(p.GetPosition(), p) for f in board.GetFootprints() for p in f.Pads()
                if p.GetNetname() == "GND" and p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]
    for z in gnd:
        polys = z.GetFilledPolysList(z.GetLayer())
        parts += [(z.GetLayer(), polys, k) for k in range(polys.OutlineCount())]
    group = list(range(len(parts)))

    def root(i):
        while group[i] != i:
            i = group[i]
        return i
    for pos, item in through:
        r = item.GetBoundingBox().GetWidth() // 2 + mm(0.3)
        hit = [i for i, (_, polys, k) in enumerate(parts) if polys.Outline(k).Collide(pos, r)]
        for i in hit[1:]:
            group[root(i)] = root(hit[0])
    out = {}
    for i in range(len(parts)):
        out.setdefault(root(i), []).append(parts[i])
    return sorted(out.values(), key=lambda g: -sum(p.Outline(k).Area() for _, p, k in g))


def inside(part, q):
    _, polys, k = part
    return polys.Contains(q, k) and not polys.CollideEdge(q, None, mm(VIA / 2 + 0.01))     # the pour keeps its own clearance


for _ in range(6):
    groups, added = pieces(), 0
    for g in groups[1:]:
        done = False
        for part in g:
            box = part[1].Outline(part[2]).BBox()
            for x in range(box.GetLeft(), box.GetRight(), mm(0.1)):
                for y in range(box.GetTop(), box.GetBottom(), mm(0.1)):
                    q = pcbnew.VECTOR2I(x, y)
                    if not done and inside(part, q) and free(q):
                        add_via(q, nets["GND"]); added += 1; done = True
            if done:
                break
    if not added:
        break
    filler.Fill(board.Zones())
print("GND pieces:", len(groups), [[round(p.Outline(k).BBox().GetCenter().x / 1e6 - 100, 1), round(p.Outline(k).BBox().GetCenter().y / 1e6 - 60, 1),
                                     round(p.Outline(k).Area() / 1e12, 2)] for g in groups[1:] for _, p, k in g])
lcsc = {p["ref"]: p["lcsc"] for p in D.PARTS if p["lcsc"]}      # read by the JLCPCB plugin
for f in board.GetFootprints():
    if f.GetReference() in lcsc:
        f.SetProperty("LCSC", lcsc[f.GetReference()])
out = os.environ.get("PCB_OUT") or os.path.join(KICAD, D.PROJECT + ".kicad_pcb")
pcbnew.SaveBoard(out, board)

# ---- clean up what KiCad reports: starved pads get a solid connection, dead ends go if nothing loses its connection
def trim(t):
    """a track that is needed but runs past its last junction: cut the tail"""
    others = [o for o in board.GetTracks() if o.GetNetCode() == t.GetNetCode() and o.m_Uuid.AsString() != t.m_Uuid.AsString() and
              (o.Type() == pcbnew.PCB_VIA_T or o.GetLayer() == t.GetLayer())]
    pads = [p for f in board.GetFootprints() for p in f.Pads() if p.GetNetCode() == t.GetNetCode() and p.IsOnLayer(t.GetLayer())]
    a, b = t.GetStart(), t.GetEnd()
    hit_a, hit_b = (any(o.HitTest(q) for o in others + pads) for q in (a, b))
    if hit_a == hit_b:
        return False
    fixed, loose = (a, b) if hit_a else (b, a)
    dx, dy = loose.x - fixed.x, loose.y - fixed.y
    n = dx * dx + dy * dy
    joints = [((q.x - fixed.x) * dx + (q.y - fixed.y) * dy) / n for o in others for q in (o.GetStart(), o.GetEnd()) if t.HitTest(q)]
    s = max([j for j in joints if j < 0.999], default=0)
    if s <= 0.001:
        return False
    q = pcbnew.VECTOR2I(int(fixed.x + s * dx), int(fixed.y + s * dy))
    (t.SetEnd if hit_a else t.SetStart)(q)
    return True


rpt = os.path.join(BUILD, "cleanup.rpt")
starved, removed, keep = set(), 0, set()
for _ in range(8):
    pcbnew.WriteDRCReport(board, rpt, pcbnew.EDA_UNITS_MILLIMETRES, True)
    text = open(rpt).read()
    pads = set(re.findall(r"[Pp]ad (\S+) \[GND\] of (\S+)", " ".join(re.findall(r"^\[starved_thermal\].*?(?=^\[|^\*\*)", text, re.M | re.S)))) - starved
    for f in board.GetFootprints():
        for p in f.Pads():
            if (p.GetNumber(), f.GetReference()) in pads:
                p.SetZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    starved |= pads
    dead = 0
    board.BuildConnectivity()
    for x, y, what, net in re.findall(r"^\[(?:track|via)_dangling\].*?@\((\S+) mm, (\S+) mm\): (Track|Via) \[([^\]]+)\]", text, re.M | re.S):
        q = pcbnew.VECTOR2I(mm(float(x)), mm(float(y)))
        for t in [t for t in board.GetTracks() if t.GetNetname() == net and (t.Type() == pcbnew.PCB_VIA_T) == (what == "Via")
                  and max(abs(t.GetPosition().x - q.x), abs(t.GetPosition().y - q.y)) < 200 and t.m_Uuid.AsString() not in keep]:
            before = board.GetConnectivity().GetUnconnectedCount(False)
            board.Remove(t); board.BuildConnectivity()
            if board.GetConnectivity().GetUnconnectedCount(False) > before:
                board.Add(t)
                if what == "Track" and trim(t):
                    dead += 1
                else:
                    keep.add(t.m_Uuid.AsString())
                board.BuildConnectivity()
            else:
                dead += 1
    removed += dead
    if not pads and not dead:
        break
    filler.Fill(board.Zones())
pcbnew.SaveBoard(out, board)

# ---- the same rules in the project file, for the editor and DRC
pro_file = os.path.join(KICAD, D.PROJECT + ".kicad_pro")
pro = json.load(open(pro_file))
pro["net_settings"]["classes"][0].update(clearance=CLEARANCE, track_width=TRACK, via_diameter=VIA, via_drill=DRILL)
pro["board"]["design_settings"].setdefault("rules", {}).update(
    min_clearance=CLEARANCE, min_track_width=TRACK, min_via_diameter=VIA, min_through_hole_diameter=DRILL,
    min_copper_edge_clearance=0.4, min_hole_to_hole=0.25, min_via_annular_width=0.1,
    min_text_height=0.45)        # the references inside the 0603 parts
json.dump(pro, open(out.replace(".kicad_pcb", ".kicad_pro"), "w"), indent=2)
print(f"tracks {tracks}, vias {vias}, stitching vias {len(stitched)}, dead ends removed {removed}, solid GND pads {sorted(starved)}")
