import json,sys,math
sys.stdout.reconfigure(encoding="utf-8")
fr=json.load(open("data/frames.json",encoding="utf-8"))["frames"]
f={x["id"]:x for x in fr}["a5_2026"]
def inpoly(pt,poly):
    x,y=pt; inside=False; n=len(poly)
    for i in range(n):
        x1,y1=poly[i]; x2,y2=poly[(i+1)%n]
        if ((y1>y)!=(y2>y)):
            xin=(x2-x1)*(y-y1)/(y2-y1)+x1
            if x<xin: inside=not inside
    return inside
def cls(p):
    s=[];r=[]
    for i,sh in enumerate(f.get("shapes",[])):
        pts=sh.get("points") or []
        if len(pts)<3: continue
        if inpoly(p,pts):
            lab=str(sh.get("label",""))
            if sh.get("solid"): s.append(f"{i}:{lab}")
            if "路" in lab: r.append(f"{i}:{lab}")
    return s,r
for p in [(2528,1728),(2560,1760),(2624,1760),(2592,1792),(2496,1792),(2560,1696),(2624,1632),(2656,1664),(2464,1696)]:
    s,r=cls(p)
    d=math.hypot(p[0]-2368,p[1]-1664)
    print(p,"d=%.0f"%d,"SOLID" if s else "", s, "ROAD" if r else "", r)
