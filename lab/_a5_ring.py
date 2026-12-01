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
cx,cy=2368,1664
for r in (160,192,224,256):
    hits=[]
    for k in range(48):
        ang=k*2*math.pi/48
        x=cx+int(round(r*math.cos(ang)/32))*32
        y=cy+int(round(r*math.sin(ang)/32))*32
        if (x,y)==(cx,cy): continue
        if ok((x,y)): hits.append((x,y))
    hits=sorted(set(hits))
    print(r,hits[:12])
