# -*- coding: utf-8 -*-
import json, io, itertools
d=json.load(io.open("data/frames.json",encoding="utf-8"))
CELL=32; W=4800//CELL; H=3600//CELL
def inpoly(x,y,pts):
    c=False; n=len(pts)
    for i in range(n):
        x1,y1=pts[i]; x2,y2=pts[(i+1)%n]
        if (y1>y)!=(y2>y):
            if x < (x2-x1)*(y-y1)/(y2-y1)+x1: c=not c
    return c
def fill_rect(g,r):
    x0=int(r[0]//CELL); y0=int(r[1]//CELL)
    x1=-(-int(r[0]+r[2])//CELL); y1=-(-int(r[1]+r[3])//CELL)
    for yy in range(max(0,y0),min(H,y1)):
        for xx in range(max(0,x0),min(W,x1)): g[yy][xx]=True
masks={}
for fr in d["frames"]:
    g=[[False]*W for _ in range(H)]
    for s in fr.get("shapes",[]):
        if not s.get("solid",False): continue
        t=s.get("type")
        if t=="rect": fill_rect(g,s["rect"])
        elif t=="polygon":
            pts=[tuple(q) for q in s["points"]]
            xs=[q[0] for q in pts]; ys=[q[1] for q in pts]
            for yy in range(max(0,int(min(ys)//CELL)),min(H,int(max(ys)//CELL)+1)):
                for xx in range(max(0,int(min(xs)//CELL)),min(W,int(max(xs)//CELL)+1)):
                    if inpoly(xx*CELL+16,yy*CELL+16,pts): g[yy][xx]=True
        elif t=="house":
            continue
    masks[fr["id"]]=g
    print(fr["id"],"solid_cells(shapes only, no house)=",sum(sum(r) for r in g))
ids=list(masks)
print("---- 卡墙风险：A 可站而 B 是实心的格数 ----")
for a,b in itertools.permutations(ids,2):
    n=sum(1 for y in range(H) for x in range(W) if not masks[a][y][x] and masks[b][y][x])
    print(f"{a}->{b}: {n}")
