import json,sys
sys.stdout.reconfigure(encoding="utf-8")
fr=json.load(open("data/frames.json",encoding="utf-8"))["frames"]
npc=json.load(open("data/npc.json",encoding="utf-8"))
if isinstance(npc,dict): npc=npc.get("npcs",npc.get("places",[]))
def inpoly(pt,poly):
    x,y=pt; inside=False; n=len(poly)
    for i in range(n):
        x1,y1=poly[i]; x2,y2=poly[(i+1)%n]
        if ((y1>y)!=(y2>y)):
            xin=(x2-x1)*(y-y1)/(y2-y1)+x1
            if x<xin: inside=not inside
    return inside
by={f["id"]:f for f in fr}
bad=0
for e in npc:
    f=by[e["frame"]]; p=e["pos"]
    solid_hit=[]; road_hit=[]
    for i,s in enumerate(f.get("shapes",[])):
        pts=s.get("points") or []
        if len(pts)<3: continue
        if inpoly(p,pts):
            lab=str(s.get("label",""))
            if s.get("solid"): solid_hit.append(f"{i}:{lab}")
            if "路" in lab: road_hit.append(f"{i}:{lab}")
    flag=[]
    if solid_hit: flag.append("SOLID"+str(solid_hit))
    if road_hit: flag.append("ROAD"+str(road_hit))
    if p[0]%32 or p[1]%32: flag.append("NOT32")
    if flag: bad+=1
    print(f'{e["frame"]:9s} {e["id"]:3s} {str(p):14s} {"  ".join(flag) or "ok"}')
print("AUDIT bad=",bad,"total=",len(npc))
