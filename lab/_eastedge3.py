import json,sys
sys.stdout.reconfigure(encoding="utf-8")
S=32.0
d=json.load(open("data/frames.json",encoding="utf-8"))
fr=[f for f in d["frames"] if f["id"]=="a5_2026"][0]
def inpoly(x,y,pts):
    c=False; n=len(pts)
    for i in range(n):
        x1,y1=pts[i]; x2,y2=pts[(i+1)%n]
        if ((y1>y)!=(y2>y)) and (x < (x2-x1)*(y-y1)/(y2-y1)+x1): c=not c
    return c
polys=[[(p[0]/S,p[1]/S) for p in s["points"]] for s in fr["shapes"] if s.get("label")=="崖"]
tun=[(p[0]/S,p[1]/S) for s in fr["shapes"] if s.get("label")=="隧道" for p in s["points"]]
res=[]
for gy in range(40,63):
    edge=None; tcell=False
    for gx in range(120,150):
        if inpoly(gx+0.5,gy+0.5,tun): tcell=True; continue
        if any(inpoly(gx+0.5,gy+0.5,p) for p in polys): edge=gx; break
    res.append(f"gy{gy}:{'T' if tcell else ''}{edge}")
print("  ".join(res))
