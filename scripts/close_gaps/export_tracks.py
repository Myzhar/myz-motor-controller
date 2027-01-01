"""Board folder to the item list for close_gaps: pads, fixed ground tracks and vias, routed tracks.  usage: export_tracks.py <folder> <out.txt>"""
import sys,re,pcbnew
d,out=sys.argv[1:3]; b=pcbnew.LoadBoard(d+'/unrouted.kicad_pcb'); ses=open(d+'/board.ses').read()
sc=1/int(re.search(r'\(resolution um (\d+)\)',ses).group(1))/1000
nets=sorted({n for n in map(str,b.GetNetsByName().keys()) if n}); I={n:k for k,n in enumerate(nets)}
pw={"VIN","VIN_F","+5V","+5V_EXT","CAN_V+"}; su={"+3V3","+3V3_EXT","+5V_ENC","+3V3A"}
o=[str(len(nets))]+[f"{n.replace(' ','_')} {.5 if n in pw else .35 if n in su else .3 if n=='GND' else .2}" for n in nets]
it=[]; F,B=pcbnew.F_Cu,pcbnew.B_Cu; X=lambda v:v/1e6-100; Y=lambda v:v/1e6-60
for f in b.GetFootprints():
    for p in f.Pads():
        ls=(1 if p.IsOnLayer(F) else 0)|(2 if p.IsOnLayer(B) else 0); npth=p.GetAttribute()==pcbnew.PAD_ATTRIB_NPTH
        if npth: ls=3
        if not ls: continue
        ps=pcbnew.SHAPE_POLY_SET(); ps=p.GetEffectivePolygon()
        L=ps.Outline(0); pts=[(X(L.CPoint(i).x),Y(L.CPoint(i).y)) for i in range(L.PointCount())]
        n=I.get(p.GetNetname(),-1)
        it.append(f"P {n} {ls} {int(p.GetAttribute()==pcbnew.PAD_ATTRIB_PTH)} {X(p.GetPosition().x):.4f} {Y(p.GetPosition().y):.4f} {len(pts)} "+" ".join(f"{x:.4f} {y:.4f}" for x,y in pts))
for t in b.GetTracks():
    n=I[t.GetNetname()]
    if t.Type()==pcbnew.PCB_VIA_T: it.append(f"V {n} 1 {X(t.GetPosition().x):.4f} {Y(t.GetPosition().y):.4f}")
    else: it.append(f"T {n} 1 {1 if t.GetLayer()==F else 2} {t.GetWidth()/1e6} {X(t.GetStart().x):.4f} {Y(t.GetStart().y):.4f} {X(t.GetEnd().x):.4f} {Y(t.GetEnd().y):.4f}")
body=ses[ses.index("(network_out"):]
for part in re.split(r"\n\s*\(net\s+",body)[1:]:
    m=re.match(r'"([^"]+)"|(\S+)',part); n=m.group(1) or m.group(2)
    if n=="GND" and "(session closed" not in ses: continue
    for w in re.finditer(r"\(path (\S+) (\d+)((?:\s+-?[\d.]+)+)\s*\)",part):
        c=[float(v)*sc for v in w.group(3).split()]; q=[(c[k]-100,-c[k+1]-60) for k in range(0,len(c),2)]
        for a,e in zip(q,q[1:]): it.append(f"T {I[n]} 0 {1 if w.group(1)=='F.Cu' else 2} {int(w.group(2))*sc} {a[0]:.4f} {a[1]:.4f} {e[0]:.4f} {e[1]:.4f}")
    for v in re.finditer(r'\(via\s+(?:"[^"]+"|\S+)\s+(-?[\d.]+)\s+(-?[\d.]+)',part): it.append(f"V {I[n]} 0 {float(v.group(1))*sc-100:.4f} {-float(v.group(2))*sc-60:.4f}")
open(out,"w").write("\n".join(o+[str(len(it))]+it)+"\n")
