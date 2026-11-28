import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
fr=[f for f in d["frames"] if f["id"]=="a5_2026"][0]
S=32
def covers(pts,gx,gy):
    # 甚至只想看矩形/简单的：用射线法
    x,y=gx*S+S/2, gy*S+S/2
    p=pts; n=len(p); inside=False
    for i in range(n):
        x1,y1=p[i]; x2,y2=p[(i+1)%n]
        if (y1>y)!=(y2>y):
            xi=(x2-x1)*(y-y1)/(y2-y1)+x1
            if x<xi: inside=not inside
    return inside
for gy in range(49,56):
    row=[]
    for gx in range(130,140):
        tag="."
        for s in fr["shapes"]:
            if s.get("type") not in ("polygon","rect"): continue
            on = covers(s["points"],gx,gy) if s.get("type")=="polygon" else (
                 s["points"][0][0]<=gx*S and gx*S+s["points"][1][0] if False else False)
            if s.get("type")=="rect":
                r=s.get("rect") or s.get("points")
                on = r[0]<=gx*S<r[0]+r[2] and r[1]<=gy*S<r[1]+r[3] if len(str(r))>0 and isinstance(r,list) and len(r)==4 else False
            if on:
                lab=s.get("label","")
                sol=bool(s.get("solid",False))
                tag=("H" if lab=="崖" else ("B" if lab=="隧道" else ("R" if "路" in lab else ("h" if s.get("type")=="house" else "?"))))
                if sol and tag=="R": tag="r"
                break
        row.append(tag)
    print(gy, " ".join(row))
