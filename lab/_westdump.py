import json,sys
sys.stdout.reconfigure(encoding="utf-8")
S=32
def inside(px,py,pts):
    c=False; n=len(pts); j=n-1
    for i in range(n):
        xi,yi=pts[i]; xj,yj=pts[j]
        if ((yi>py)!=(yj>py)) and (px<(xj-xi)*(py-yi)/(yj-yi)+xi): c=not c
        j=i
    return c
d=json.load(open("data/frames.json",encoding="utf-8"))
fr=d["frames"][1]
for s in fr["shapes"]:
    if s.get("label")!="崖": continue
    xs=[p[0] for p in s["points"]]; ys=[p[1] for p in s["points"]]
    if not (min(xs)<=S and (max(xs)-min(xs))/S<40): continue
    pts=s["points"]; rows={}
    for gy in range(int(min(ys)//S),int(max(ys)//S)+1):
        for gx in range(26,-1,-1):
            if inside(gx*S+16,gy*S+16,pts): rows[gy]=gx; break
    print("west edges gy8..94:")
    print(" ".join(f"{g}:{rows.get(g,'-')}" for g in range(8,95)))
