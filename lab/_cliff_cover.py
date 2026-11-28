import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
np=json.load(open("data/npc.json",encoding="utf-8")); S=32
def inside(px,py,pts):
    n=len(pts); c=False; j=n-1
    for i in range(n):
        xi,yi=pts[i]; xj,yj=pts[j]
        if ((yi>py)!=(yj>py)) and (px<(xj-xi)*(py-yi)/(yj-yi)+xi): c=not c
        j=i
    return c
fr={f["id"]:f for f in d["frames"]}
def cliffs(fid):
    return [[(p[0],p[1]) for p in s["points"]] for s in fr[fid]["shapes"] if s.get("label")=="崖"]
def inc(fid,px,py):
    return any(inside(px,py,p) for p in cliffs(fid))
print("-- NPC 在崖内 --")
items = np if isinstance(np,list) else np.get("npcs",np)
for e in (items if isinstance(items,list) else []):
    fid=e.get("frame"); x,y=e.get("pos",[0,0])
    if inc(fid,x,y): print("  ",fid,e.get("id"),(x,y),(x//S,y//S),"facing",e.get("facing"))
print("-- hotspot 在崖内 --")
for fid,f in fr.items():
    for s in f["shapes"]:
        if s.get("type")=="circle" and s.get("label") and not s.get("solid"):
            cx,cy=s["center"]
            if inc(fid,cx,cy): print("  ",fid,s["label"],(cx//S,cy//S))
