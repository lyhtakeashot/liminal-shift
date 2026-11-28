import json,sys
sys.stdout.reconfigure(encoding="utf-8")
S=32
d=json.load(open("data/frames.json",encoding="utf-8"))
def inside(px,py,pts):
    n=len(pts); c=False; j=n-1
    for i in range(n):
        xi,yi=pts[i]; xj,yj=pts[j]
        if ((yi>py)!=(yj>py)) and (px<(xj-xi)*(py-yi)/(yj-yi)+xi): c=not c
        j=i
    return c
def solid(fid,gx,gy):
    f=[x for x in d["frames"] if x["id"]==fid][0]
    for s in f["shapes"]:
        if not s.get("solid"): continue
        if s.get("type")=="rect":
            x,y,w,h=s["rect"]
            if x<=gx*S+16<x+w and y<=gy*S+16<y+h: return True
        elif s.get("type")=="polygon":
            if inside(gx*S+16,gy*S+16,[(p[0],p[1]) for p in s["points"]]): return True
    return False
for fid in ("a2_1951","a3_1976"):
    for gx in (126,127,128,129,130,131,132,133,134,135):
        print(fid,gx,"solid14" ,solid(fid,gx,14),"solid18",solid(fid,gx,18))
