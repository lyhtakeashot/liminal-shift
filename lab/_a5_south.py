import json,sys,math
sys.stdout.reconfigure(encoding="utf-8")
f={x["id"]:x for x in json.load(open("data/frames.json",encoding="utf-8"))["frames"]}["a5_2026"]
def inpoly(pt,poly):
    x,y=pt; inside=False; n=len(poly)
    for i in range(n):
        x1,y1=poly[i]; x2,y2=poly[(i+1)%n]
        if ((y1>y)!=(y2>y)):
            xin=(x2-x1)*(y-y1)/(y2-y1)+x1
            if x<xin: inside=not inside
    return inside
def ok(p):
    for sh in f.get("shapes",[]):
        pts=sh.get("points") or []
        if len(pts)<3: continue
        if inpoly(p,pts):
            lab=str(sh.get("label",""))
            if sh.get("solid") or "路" in lab: return False
    return True
out=[]
for y in range(1824,2017,32):
    for x in range(2176,2625,32):
        if ok((x,y)): out.append((x,y,round(math.hypot(x-2368,y-1664))))
for t in out: print(t)
print("n",len(out))
