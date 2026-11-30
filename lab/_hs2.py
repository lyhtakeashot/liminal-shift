import json,sys,math
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
fr=[f for f in d["frames"] if f["id"]=="a5_2026"][0]
T=32
def inpoly(px,py,pts):
    n=len(pts); c=False; j=n-1
    for i in range(n):
        xi,yi=pts[i][0],pts[i][1]; xj,yj=pts[j][0],pts[j][1]
        if ((yi>py)!=(yj>py)) and (px < (xj-xi)*(py-yi)/(yj-yi)+xi): c=not c
        j=i
    return c
solids=[]
for sh in fr["shapes"]:
    if not sh.get("solid"): continue
    if sh.get("type")=="rect":
        x,y,w,h=sh["rect"]; solids.append(("r",(x,x+w,y,y+h)))
    elif sh.get("type")=="polygon":
        pts=sh.get("points") or []
        if pts: solids.append(("p",pts))
def walk(gx,gy):
    px,py=gx*T+T/2, gy*T+T/2
    for kind,v in solids:
        if kind=="r":
            if v[0]<=px<v[1] and v[2]<=py<v[3]: return False
        else:
            if inpoly(px,py,v): return False
    return True
for name,pos in (("toyshop",(2496,1984)),("school",(896,1920))):
    gx,gy=pos[0]//T,pos[1]//T
    print("==",name,"origin",gx,gy)
    for dy in range(6,14):
        row=[]
        for dx in range(-2,22):
            if walk(gx+dx,gy+dy): row.append(dx)
        if row: print("  gy+%d walkable dx:"%dy,row[:12])
