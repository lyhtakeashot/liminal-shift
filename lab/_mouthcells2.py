import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
fr=[f for f in d["frames"] if f["id"]=="a5_2026"][0]
S=32
def in_poly(p,gx,gy):
    x,y=gx*S+16, gy*S+16
    n=len(p); ins=False
    for i in range(n):
        x1,y1=p[i]; x2,y2=p[(i+1)%n]
        if (y1>y)!=(y2>y):
            xi=(x2-x1)*(y-y1)/(y2-y1)+x1
            if x<xi: ins=not ins
    return ins
def in_rect(r,gx,gy):
    return r[0]<=gx*S<r[0]+r[2] and r[1]<=gy*S<r[1]+r[3]
for gy in range(48,56):
    line=[]
    for gx in range(128,141):
        tags=[]
        for s in fr["shapes"]:
            t=s.get("type")
            if t=="polygon": on=in_poly(s["points"],gx,gy)
            elif t=="rect": on=in_rect(s["rect"],gx,gy)
            elif t=="house": on=False
            else: on=False
            if not on: continue
            lab=str(s.get("label",""))
            if lab=="崖": tags.append("崖")
            elif lab=="隧道": tags.append("隧")
            elif "路" in lab: tags.append("路")
        line.append(("".join(tags) or ".").ljust(2))
    print(gy," ".join(line))
