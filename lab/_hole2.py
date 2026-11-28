import sys,json
sys.stdout.reconfigure(encoding="utf-8")
S=32
d=json.load(open("data/frames.json",encoding="utf-8"))
fr=[f for f in d["frames"] if f["id"]=="a5_2026"][0]
cliffs=[(i,s) for i,s in enumerate(fr["shapes"]) if s.get("label")=="崖"]
def inpoly(px,py,pts):
    c=False;n=len(pts)
    for i in range(n):
        x1,y1=pts[i];x2,y2=pts[(i+1)%n]
        if ((y1>py)!=(y2>py)) and (px<(x2-x1)*(py-y1)/(y2-y1)+x1): c=not c
    return c
for gy in (80,82,84,86,88):
    py=gy*S+16; row=""
    for gx in range(0,32):
        px=gx*S+16
        hits=[i for i,s in cliffs if inpoly(px,py,s["points"])]
        row += ("." if not hits else (str(len(hits)) if len(hits)<9 else "#"))
    print("gy%3d %s"%(gy,row))
print("cliff shapes:",[(i,len(s["points"]),s.get("note","")[:16]) for i,s in cliffs])
