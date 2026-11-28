import json,sys
sys.stdout.reconfigure(encoding="utf-8")
P="data/frames.json"; d=json.load(open(P,encoding="utf-8")); S=32
ROWS=list(range(48,56))   # 主路 50..53 上下各扩 2 行
def inside(px,py,pts):
    n=len(pts); c=False; j=n-1
    for i in range(n):
        xi,yi=pts[i]; xj,yj=pts[j]
        if ((yi>py)!=(yj>py)) and (px<(xj-xi)*(py-yi)/(yj-yi)+xi): c=not c
        j=i
    return c
def edge_west(pts,gy):
    m=None
    for gx in range(0,30):
        if inside(gx*S+16,gy*S+16,pts): m=gx
    return m
def edge_east(pts,gy):
    ys=[p[1] for p in pts]; xs=[p[0] for p in pts]
    for gx in range(int(max(xs)//S),60,-1):
        if inside(gx*S+16,gy*S+16,pts): return gx
    return None
for fr in d["frames"]:
    for s in fr["shapes"]:
        if s.get("label")!="崖": continue
        pts=[(p[0],p[1]) for p in s["points"]]
        xs=[p[0] for p in pts]; ys=[p[1] for p in pts]
        gy0=int(min(ys)//S); gy1=int(max(ys)//S)
        if min(xs)<=S and max(xs)<=20*S:      # 西带
            rows={gy:edge_west(pts,gy) for gy in range(gy0,gy1)}
            rows={k:v for k,v in rows.items() if v is not None}
            E=max(v for k,v in rows.items() if 50<=k<54)
            for gy in ROWS:
                if gy in rows: rows[gy]=E+1
            new=[[0,gy0*S]]
            for gy in range(gy0,gy1):
                x=rows.get(gy,rows.get(gy-1,10))
                if gy==gy0 or rows.get(gy-1)!=x: new.append([x*S,gy*S])
                new.append([x*S,(gy+1)*S])
            new.append([0,gy1*S]); s["points"]=new
        elif max(xs)>=(149*S):                # 东带
            rows={gy:edge_east(pts,gy) for gy in range(gy0,gy1)}
            rows={k:v for k,v in rows.items() if v is not None}
            if not rows: continue
            E=min(v for k,v in rows.items() if 50<=k<54)
            if fr["id"]!="a5_2026": continue
            for gy in ROWS:
                if gy in rows: rows[gy]=E+1
            xmax=max(xs); new=[[xmax,gy0*S]]
            for gy in range(gy0,gy1):
                x=rows.get(gy,rows.get(gy-1,136))
                if gy==gy0 or rows.get(gy-1)!=x: new.append([x*S,gy*S])
                new.append([x*S,(gy+1)*S])
            new.append([xmax,gy1*S]); s["points"]=new
json.dump(d,open(P,"w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
print("recess 48..55 applied")
