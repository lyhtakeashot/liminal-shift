import json,sys
sys.stdout.reconfigure(encoding="utf-8")
S=32
d=json.load(open("data/frames.json",encoding="utf-8"))
def inside(px,py,pts):
    c=False; n=len(pts); j=n-1
    for i in range(n):
        xi,yi=pts[i]; xj,yj=pts[j]
        if ((yi>py)!=(yj>py)) and (px<(xj-xi)*(py-yi)/(yj-yi)+xi): c=not c
        j=i
    return c
for fid in ("a4_2001","a5_2026"):
    fr=[f for f in d["frames"] if f["id"]==fid][0]
    print("==",fid)
    for s in fr["shapes"]:
        if s.get("label")!="崖": continue
        pts=[tuple(p) for p in s["points"]]
        xs=[p[0] for p in pts]; ys=[p[1] for p in pts]
        if max(xs) < 140*S and min(xs) < 20*S:      # west band
            rows=[]
            for gy in range(0,112):
                e=None
                for gx in range(0,25):
                    if inside(gx*S+16,gy*S+16,pts): e=gx; break
                if e is not None: rows.append((gy,e))
            print("  west band gy0..111 edges:",rows[8:20]," ... around road:",[r for r in rows if 46<=r[0]<=57])
        elif max(xs) >= 149*S:                       # east band
            rows=[]
            for gy in range(0,112):
                e=None
                for gx in range(120,150):
                    if inside(gx*S+16,gy*S+16,pts): e=gx; break
                if e is not None: rows.append((gy,e))
            print("  east band around road:",[r for r in rows if 44<=r[0]<=60])
