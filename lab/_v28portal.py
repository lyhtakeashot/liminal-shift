import json,sys
sys.stdout.reconfigure(encoding="utf-8")
S=32; P="data/frames.json"
d=json.load(open(P,encoding="utf-8"))
def inside(px,py,pts):
    c=False; n=len(pts); j=n-1
    for i in range(n):
        xi,yi=pts[i]; xj,yj=pts[j]
        if ((yi>py)!=(yj>py)) and (px<(xj-xi)*(py-yi)/(yj-yi)+xi): c=not c
        j=i
    return c
def rows_of(pts,kind):
    ys=[p[1] for p in pts]; y0=int(min(ys)//S); y1=int(max(ys)//S); out={}
    for gy in range(y0,y1+1):
        e=None
        rng=range(120,150) if kind=="east" else range(26,-1,-1)
        for gx in rng:
            if inside(gx*S+16,gy*S+16,pts): e=gx; break
        if e is not None: out[gy]=e
    return out,y0,y1
def rebuild(kind,rows,y0,y1,outer):
    pts=[[outer if kind=="east" else 0,y0*S]]; prev=None
    for gy in range(y0,y1):
        x=rows.get(gy,prev)
        if x is None: continue
        if prev is None or x!=prev: pts.append([x*S,gy*S])
        pts.append([x*S,(gy+1)*S]); prev=x
    pts.append([outer if kind=="east" else 0,y1*S])
    return pts
for fr in d["frames"]:
    if fr["id"] not in ("a4_2001","a5_2026"): continue
    for s in fr["shapes"]:
        if s.get("label")!="崖": continue
        pts=[tuple(p) for p in s["points"]]; xs=[p[0] for p in pts]; ys=[p[1] for p in pts]
        xmin,xmax=min(xs),max(xs)
        if xmax>=149*S and (xmax-xmin)>1000: kind="east"
        elif xmin<=S and xmax<40*S: kind="west"
        else: continue
        rows,y0,y1=rows_of(pts,kind)
        road=[rows[g] for g in range(50,54) if g in rows]
        if not road:
            print(fr["id"],kind,"SKIP no road rows"); continue
        key = max(road) if kind=="west" else min(road)
        print(fr["id"],kind,"road",road,"key",key,"y",y0,y1)
        print("  before", [f"{g}:{rows[g]}" for g in range(44,63) if g in rows])
        for gy in range(48,61):
            if gy in rows: rows[gy]=key
        print("  after ", [f"{g}:{rows[g]}" for g in range(44,63) if g in rows])
        s["points"]=rebuild(kind,rows,y0,y1,xmax if kind=="east" else 0)
json.dump(d,open(P,"w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
print("written")
