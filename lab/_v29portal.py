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
for fr in d["frames"]:
    if fr["id"] not in ("a4_2001","a5_2026"): continue
    for s in fr["shapes"]:
        if s.get("label")!="崖": continue
        pts=[tuple(p) for p in s["points"]]; xs=[p[0] for p in pts]; ys=[p[1] for p in pts]
        xmin,xmax=min(xs),max(xs)
        w=(xmax-xmin)/S
        if not (xmax>=149*S and 10<=w<=20): continue
        y0=int(min(ys)//S); y1=int(max(ys)//S); rows={}
        for gy in range(y0,y1+1):
            e=None
            for gx in range(120,150):
                if inside(gx*S+16,gy*S+16,pts): e=gx; break
            if e is not None: rows[gy]=e
        print(fr["id"],"east band rows before",[f"{g}:{rows[g]}" for g in range(44,63) if g in rows])
        key=135
        for gy in range(48,61):
            if gy in rows: rows[gy]=key
        print(fr["id"],"east band rows after ",[f"{g}:{rows[g]}" for g in range(44,63) if g in rows])
        out=[[xmax,y0*S]]; prev=None
        for gy in range(y0,y1):
            x=rows.get(gy,prev)
            if x is None: continue
            if prev is None or x!=prev: out.append([x*S,gy*S])
            out.append([x*S,(gy+1)*S]); prev=x
        out.append([xmax,y1*S]); s["points"]=out
json.dump(d,open(P,"w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
print("east written")
