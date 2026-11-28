import json,sys
sys.stdout.reconfigure(encoding="utf-8")
P="data/frames.json"; d=json.load(open(P,encoding="utf-8")); S=32
R0,R1=50,54
def inside(px,py,pts):
    n=len(pts); c=False; j=n-1
    for i in range(n):
        xi,yi=pts[i]; xj,yj=pts[j]
        if ((yi>py)!=(yj>py)) and (px<(xj-xi)*(py-yi)/(yj-yi)+xi): c=not c
        j=i
    return c
for fr in d["frames"]:
    fr["shapes"]=[s for s in fr["shapes"] if s.get("note")!="v25 tunnel west"]
    west=None
    for s in fr["shapes"]:
        if s.get("label")!="崖": continue
        pts=[(p[0],p[1]) for p in s["points"]]
        xs=[p[0] for p in pts]
        if min(xs)<=S and max(xs)<=20*S: west=[(p[0],p[1]) for p in s["points"]]; break
    assert west
    for gy in range(R0,R1):
        yc=gy*S+16; m=None
        for gx in range(0,30):
            if inside(gx*S+16,yc,west): m=gx
        if m is None: continue
        fr["shapes"].append({"type":"polygon","points":[[m*S,gy*S],[(m+1)*S,gy*S],[(m+1)*S,(gy+1)*S],[m*S,(gy+1)*S]],
                             "solid":True,"label":"隧道","color":"#000000","note":"v25 tunnel west"})
    print(fr["id"],"west black rows done")
json.dump(d,open(P,"w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
