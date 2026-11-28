import json,sys
sys.stdout.reconfigure(encoding="utf-8")
S=32.0
d=json.load(open("data/frames.json",encoding="utf-8"))
fr=[f for f in d["frames"] if f["id"]=="a5_2026"][0]
def inpoly(x,y,pts):
    c=False; n=len(pts)
    for i in range(n):
        x1,y1=pts[i]; x2,y2=pts[(i+1)%n]
        if ((y1>y)!=(y2>y)) and (x < (x2-x1)*(y-y1)/(y2-y1)+x1): c=not c
    return c
for (gx,gy) in [(131+0.5,48+0.5),(133+0.5,48+0.5),(131+0.5,54+0.5),(131+0.5,55+0.5)]:
    for s in fr["shapes"]:
        if not s.get("solid"): continue
        t=s.get("type")
        hit=False
        if t=="rect":
            x,y,w,h=s["rect"]; hit = x/S<=gx<(x+w)/S and y/S<=gy<(y+h)/S
        elif t=="polygon":
            hit = inpoly(gx,gy,[(p[0]/S,p[1]/S) for p in s["points"]])
        if hit:
            xs=[p[0]/S for p in s["points"]] if t=="polygon" else [s["rect"][0]/S]
            print(f'cell=({gx:.0f},{gy:.0f}) label={s.get("label","")!r} note={s.get("note","")[:40]!r} xmin={min(xs):.0f}')
