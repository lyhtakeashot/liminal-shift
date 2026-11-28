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
    for s in fr["shapes"]:
        if s.get("label")!="崖": continue
        xs=[p[0] for p in s["points"]]
        if not (max(xs)>=149*S and 10<=(max(xs)-min(xs))/S<=20): continue
        rows={}
        for gy in range(44,62):
            for gx in range(120,150):
                if inside(gx*S+16,gy*S+16,s["points"]): rows[gy]=gx; break
        print(fid,"east edge",[f"{g}:{rows.get(g)}" for g in range(44,62)])
