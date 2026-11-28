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
    if fr["id"]!="a5_2026": continue
    for s in fr["shapes"]:
        if s.get("label")!="崖": continue
        pts=[tuple(p) for p in s["points"]]; xs=[p[0] for p in pts]; ys=[p[1] for p in pts]
        w=(max(xs)-min(xs))/S
        if not (max(xs)>=149*S and 10<=w<=20): continue   # east band
        y0=int(min(ys)//S); y1=int(max(ys)//S); rows={}
        for gy in range(y0,y1+1):
            for gx in range(120,150):
                if inside(gx*S+16,gy*S+16,pts): rows[gy]=gx; break
        print("before",[f"{g}:{rows.get(g)}" for g in range(45,61)])
        for gy in (48,49,54,55):
            if gy in rows: rows[gy]=133
        print("after ", [f"{g}:{rows.get(g)}" for g in range(45,61)])
        out=[[max(xs),y0*S]]; prev=None
        for gy in range(y0,y1):
            x=rows.get(gy,prev)
            if x is None: continue
            if prev is None or x!=prev: out.append([x*S,gy*S])
            out.append([x*S,(gy+1)*S]); prev=x
        out.append([max(xs),y1*S]); s["points"]=out
json.dump(d,open(P,"w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
print("done")
