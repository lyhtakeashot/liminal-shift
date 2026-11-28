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
def solid_cells(fr):
    out=set()
    for s in fr["shapes"]:
        if not s.get("solid"): continue
        if s.get("type")=="rect":
            x,y,w,h=s["rect"]
            for gx in range(int(x//S),int((x+w-1)//S)+1):
                for gy in range(int(y//S),int((y+h-1)//S)+1):
                    out.add((gx,gy))
        elif s.get("type")=="polygon":
            pts=[(p[0],p[1]) for p in s["points"]]
            xs=[p[0] for p in pts]; ys=[p[1] for p in pts]
            for gx in range(int(min(xs)//S)-1,int(max(xs)//S)+2):
                for gy in range(int(min(ys)//S)-1,int(max(ys)//S)+2):
                    if inside(gx*S+16,gy*S+16,pts): out.add((gx,gy))
        elif s.get("type")=="circle":
            c0=s["center"]; r=s.get("radius",0)
            for gx in range(int((c0[0]-r)//S)-1,int((c0[0]+r)//S)+2):
                for gy in range(int((c0[1]-r)//S)-1,int((c0[1]+r)//S)+2):
                    if (gx*S+16-c0[0])**2+(gy*S+16-c0[1])**2<=r*r: out.add((gx,gy))
    return out
fr={f["id"]:f for f in d["frames"]}
a4=solid_cells(fr["a4_2001"]); a5=solid_cells(fr["a5_2026"])
print("a4 solid",len(a4),"a5 solid",len(a5))
print("a5 隧道口 135,50..53 =>",[ (135,gy) in a5 for gy in range(50,54)])
print("a5 135,54/49 边界 =>",(135,54) in a5,(135,49) in a5)
print("a5 134,51 可走? =>",(134,51) not in a5)
diff=a5-a4; print("a5 新增实心(diff)",len(diff),sorted(diff)[:8])
diff2=a4-a5; print("a5 少掉的实心",len(diff2),sorted(diff2)[:8])
