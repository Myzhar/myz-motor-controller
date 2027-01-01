"""close_gaps result to board.ses in the board folder.  usage: import_tracks.py <result> <folder>"""
import sys
L={"1":"F.Cu","2":"In2.Cu","4":"B.Cu"}
src,d=sys.argv[1:3]; N={}
for l in open(src):
    q=l.split()
    if q[0]=="T": N.setdefault(q[1],[]).append(f'(wire (path {L[q[2]]} {round(float(q[3])*1e4)} {(float(q[4])+100)*1e4:.0f} {-(float(q[5])+60)*1e4:.0f} {(float(q[6])+100)*1e4:.0f} {-(float(q[7])+60)*1e4:.0f}))')
    else: N.setdefault(q[1],[]).append(f'(via "V" {(float(q[2])+100)*1e4:.0f} {-(float(q[3])+60)*1e4:.0f})')
open(d+"/board.ses","w").write("(session closed\n (resolution um 10)\n (network_out\n"+"".join(f'\n  (net "{n}"\n   '+"\n   ".join(w)+"\n  )" for n,w in N.items())+"\n ))\n")
