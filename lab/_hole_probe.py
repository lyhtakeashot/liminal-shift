import sys,json
sys.stdout.reconfigure(encoding="utf-8")
S=32;W=4800;H=3600
d=json.load(open("data/frames.json",encoding="utf-8"))
fr=[f for f in d["frames"] if f["id"]=="a5_2026"][0]

def inpoly(px,py,pts):
    c=False; n=len(pts)
    for i in range(n):
        x1,y1=pts[i]; x2,y2=pts[(i+1)%n]
        if ((y1>py)!=(y2>py)) and (px < (x2-x1)*(py-y1)/(y2-y1)+x1): c=not c
    return c

def covers(s,px,py):
    t=s.get("type")
    if t=="rect":
        x,y,w,h=s["rect"]
        return x<=px<x+w and y<=py<y+h
    if t=="polygon":
        return inpoly(px,py,[(p[0],p[1]) for p in s["points"]])
    if t=="circle":
        cx,cy=s["center"]; r=s.get("radius",0)
        return (px-cx)**2+(py-cy)**2<=r*r
    return False

# 扫 gy=80..89 每行，找山体内部的空洞
for gy in (78,80,82,84,86,88):
    py=gy*S+16
    holes=[]
    for gx in range(0,150):
        px=gx*S+16
        cl=[s for s in fr["shapes"] if s.get("label")=="崖" and covers(s,px,py)]
        ot=[s.get("label") or s.get("type") for s in fr["shapes"] if s is not None and covers(s,px,py) and s.get("label")!="崖"]
        if cl and ot: holes.append((gx,ot))
    if holes: print("gy",gy,"被别的形状盖住的格:",holes[:12],"...total",len(holes))
    else: print("gy",gy,"无重叠")
