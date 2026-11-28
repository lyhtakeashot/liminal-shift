import json,sys
sys.stdout.reconfigure(encoding="utf-8")
S=32
d=json.load(open("data/frames.json",encoding="utf-8"))
def inside(px,py,pts):
    c=False; n=len(pts); j=n-1
    for i in range(n):
        xi,yi=pts[i]; xj,yj=pts[j]
        if ((yi>py)!=(yj>py)) and (px<(xj-xi)*(py-yi)/(yj-yi)+xi): c=not c
        j=i
    return c
def cells(fr,x0,x1):
    out=set()
    for s in fr["shapes"]:
        if not s.get("solid"): continue
        if "rect" in s:
            x,y,w2,h=s["rect"]
            for gx in range(int(x//S),int((x+w2-1)//S)+1):
                for gy in range(int(y//S),int((y+h-1)//S)+1): out.add((gx,gy))
        elif "points" in s:
            xs=[p[0] for p in s["points"]]; ys=[p[1] for p in s["points"]]
            for gx in range(max(x0,int(min(xs)//S)),min(x1,int(max(xs)//S))+1):
                for gy in range(40,66):
                    if inside(gx*S+16,gy*S+16,s["points"]): out.add((gx,gy))
    return out
fr={f["id"]:f for f in d["frames"]}
for a,b in (("a3_1976","a5_2026"),):
    for rngx in ((0,20),(130,150)):
        A=cells(fr[a],*rngx); B=cells(fr[b],*rngx)
        print(a,"vs",b,"x",rngx,"onlyA",sorted(A-B),"onlyB",sorted(B-A))
