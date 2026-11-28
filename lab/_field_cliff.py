import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8")); S=32
def inside(px,py,pts):
    n=len(pts); c=False; j=n-1
    for i in range(n):
        xi,yi=pts[i]; xj,yj=pts[j]
        if ((yi>py)!=(yj>py)) and (px<(xj-xi)*(py-yi)/(yj-yi)+xi): c=not c
        j=i
    return c
for fr in d["frames"]:
    cliff=[]
    for s in fr["shapes"]:
        if s.get("label")=="崖": cliff.append([(p[0],p[1]) for p in s["points"]])
    def inc(gx,gy):
        return any(inside(gx*S+16,gy*S+16,p) for p in cliff)
    bad_field=0; tot_field=0
    for s in fr["shapes"]:
        if s.get("type")=="rect" and not s.get("label") and not s.get("solid"):
            x,y,w,h=s["rect"]
            if w>=200 and h>=200:
                tot_field+=1
                gx0,gy0=int(x//S),int(y//S); gx1,gy1=int((x+w-1)//S),int((y+h-1)//S)
                hit=sum(1 for gx in range(gx0,gx1+1) for gy in range(gy0,gy1+1) if inc(gx,gy))
                if hit: bad_field+=1; print(fr["id"],"田块",x,y,w,h,"被压",hit,"格")
    print(fr["id"],"field rects",tot_field,"被压",bad_field)
