import json,sys
sys.stdout.reconfigure(encoding="utf-8")
P="data/frames.json"; d=json.load(open(P,encoding="utf-8")); S=32
R0,R1=50,54
def inside(px,py,pts):
    n=len(pts); c=False; j=n-1
    for i in range(n):
        xi,yi=pts[i]; xj,yj=pts[j]
        if ((yi>py)!=(yj>py)) and (px<(xj-xi)*(py-yi)/(yj-yi)+xi): c=not c
        j=i
    return c
for fr in d["frames"]:
    fr["shapes"]=[s for s in fr["shapes"] if s.get("note")!="v25 tunnel west"]
    for s in fr["shapes"]:
        if s.get("label")!="崖": continue
        pts=[(p[0],p[1]) for p in s["points"]]
        xs=[p[0] for p in pts]; ys=[p[1] for p in pts]
        if not (min(xs)<=S and max(xs)<=20*S): continue
        gy0=int(min(ys)//S); gy1=int(max(ys)//S)
        rows={}
        for gy in range(gy0,gy1):
            yc=gy*S+16; m=None
            for gx in range(0,30):
                if inside(gx*S+16,yc,pts): m=gx
            if m is not None: rows[gy]=m
        E=max(rows[gy] for gy in range(R0,R1) if gy in rows)   # 四行统一到最外沿
        for gy in range(R0,R1):
            if gy in rows: rows[gy]=E+2                        # 崖体退到 E+2
        xmin=min(xs); new=[[xmin,gy0*S]]
        for gy in range(gy0,gy1):
            x=rows[gy]
            if gy==gy0 or rows[gy-1]!=x: new.append([x*S,gy*S])
            new.append([x*S,(gy+1)*S])
        new.append([xmin,gy1*S]); s["points"]=new
        # 黑：E..E+1 两格厚会让嘴更深，但用户要 1 格 → E..E+1 只取 E
        fr["shapes"].append({"type":"polygon","points":[[E*S,R0*S],[(E+2)*S,R0*S],[(E+2)*S,R1*S],[E*S,R1*S]],
                             "solid":True,"label":"隧道","color":"#000000","note":"v25 tunnel west"})
        print(fr["id"],"E=",E)
json.dump(d,open(P,"w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
