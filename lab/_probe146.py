import json,sys
sys.stdout.reconfigure(encoding="utf-8")
S=32
def inside(px,py,pts):
    c=False; n=len(pts); j=n-1
    for i in range(n):
        xi,yi=pts[i]; xj,yj=pts[j]
        if ((yi>py)!=(yj>py)) and (px<(xj-xi)*(py-yi)/(yj-yi)+xi): c=not c
        j=i
    return c
def probe(path):
    d=json.load(open(path,encoding="utf-8")); fr=d["frames"][1]; px,py=4700,1500; hit=[]
    for s in fr["shapes"]:
        if not s.get("solid"): continue
        if "rect" in s:
            x,y,w,h=s["rect"]
            if x<=px<x+w and y<=py<y+h: hit.append(("rect",s.get("label")))
        elif "points" in s and inside(px,py,s["points"]): hit.append((s.get("type"),s.get("label")))
    return hit
print("NOW a2:",probe("data/frames.json"))
print("HEAD a2:",probe("lab/_head_frames.json"))
