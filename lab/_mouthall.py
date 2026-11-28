import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
S=32
def in_poly(p,gx,gy):
    x,y=gx*S+16, gy*S+16; n=len(p); ins=False
    for i in range(n):
        x1,y1=p[i]; x2,y2=p[(i+1)%n]
        if (y1>y)!=(y2>y):
            xi=(x2-x1)*(y-y1)/(y2-y1)+x1
            if x<xi: ins=not ins
    return ins
def in_rect(r,gx,gy): return r[0]<=gx*S<r[0]+r[2] and r[1]<=gy*S<r[1]+r[3]
for fr in d["frames"]:
    print("==",fr["id"])
    for gy in (50,53):
        line=[]
        for gx in list(range(128,140))+[None]+list(range(4,14)):
            if gx is None: line.append("|"); continue
            tags=[]
            for s in fr["shapes"]:
                t=s.get("type")
                on = in_poly(s["points"],gx,gy) if t=="polygon" else (in_rect(s["rect"],gx,gy) if t=="rect" else False)
                if not on: continue
                lab=str(s.get("label",""))
                tags.append("崖" if lab=="崖" else ("隧" if lab=="隧道" else ("路" if "路" in lab else "")))
            line.append(("".join(t for t in tags if t) or ".").ljust(2))
        print(gy," ".join(line))
