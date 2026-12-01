import json,sys,math
sys.stdout.reconfigure(encoding="utf-8")
fr=json.load(open("data/frames.json",encoding="utf-8"))["frames"]
by={f["id"]:f for f in fr}
f=by["a5_2026"]
def inpoly(pt,poly):
    x,y=pt; inside=False; n=len(poly)
    for i in range(n):
        x1,y1=poly[i]; x2,y2=poly[(i+1)%n]
        if ((y1>y)!=(y2>y)):
            xin=(x2-x1)*(y-y1)/(y2-y1)+x1
            if x<xin: inside=not inside
    return inside
def cls(p):
    solid=[];road=[]
    for i,s in enumerate(f.get("shapes",[])):
        pts=s.get("points") or []
        if len(pts)<3: continue
        if inpoly(p,pts):
            lab=str(s.get("label",""))
            if s.get("solid"): solid.append(f"{i}:{lab}")
            if "路" in lab: road.append(f"{i}:{lab}")
    return solid,road
# 树心
tree=None
for s in f.get("shapes",[]):
    if "槐" in str(s.get("label","")):
        tree=s.get("center"); rad=s.get("radius")
print("tree", tree, rad)
cx,cy=tree
outs=[]
for dy in range(-8,9):
    for dx in range(-10,11):
        p=(cx+dx*32, cy+dy*32)
        d=math.hypot(dx*32,dy*32)
        if d<rad*1.15: continue
        so,ro=cls(p)
        if so or ro: continue
        outs.append((d,p))
outs.sort()
for d,p in outs[:14]: print(f"d={d:6.1f} {p}")
print("cands",len(outs))
