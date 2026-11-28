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
out=[]
for gy in range(40,63):
    xs=[]
    for s in fr["shapes"]:
        if s.get("label")!="崖": continue
        pts=[(p[0]/S,p[1]/S) for p in s["points"]]
        if inpoly(140.5,gy+0.5,pts):
            xs.append(min(p[0] for p in pts))
    out.append((gy,min(xs) if xs else None))
print(" ".join(f"{g}:{v}" for g,v in out))
