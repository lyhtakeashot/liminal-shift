import json,sys
from collections import Counter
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

def rows_of(pts, kind):
    ys=[p[1] for p in pts]; y0=int(min(ys)//S); y1=int(max(ys)//S)
    out={}
    for gy in range(y0,y1):
        e=None
        rng = range(120,150) if kind=="east" else range(24,-1,-1)
        for gx in rng:
            if inside(gx*S+16,gy*S+16,pts): e=gx; break
        if e is not None: out[gy]=e
    return out,y0,y1

def rebuild(kind,rows,y0,y1,outer):
    pts=[]
    if kind=="east": pts.append([outer,y0*S])
    else: pts.append([0,y0*S])
    prev=None
    for gy in range(y0,y1):
        x=rows.get(gy,prev)
        if x is None: continue
        if prev is None or x!=prev:
            pts.append([x*S,gy*S])
        pts.append([x*S,(gy+1)*S])
        prev=x
    if kind=="east": pts.append([outer,y1*S])
    else: pts.append([0,y1*S])
    return pts

report=[]
for fr in d["frames"]:
    for s in fr["shapes"]:
        if s.get("label")!="崖": continue
        pts=[tuple(p) for p in s["points"]]
        xs=[p[0] for p in pts]
        if max(xs)>=149*S: kind="east"
        elif min(xs)<=S and max(xs)<40*S: kind="west"
        else: continue
        rows,y0,y1=rows_of(pts,kind)
        if not rows: continue
        base=Counter(rows.values()).most_common(1)[0][0]
        bulge=[g for g,v in rows.items() if v!=base]
        if not bulge: continue
        lo,hi=min(bulge),max(bulge)
        lo2,hi2=lo-2,hi+2
        edge_at_lo=rows[lo]; edge_at_hi=rows[hi]
        before=" ".join(f"{g}:{rows[g]}" for g in range(lo-3,hi+4) if g in rows)
        for gy in range(lo2,hi2+1):
            if gy in rows: rows[gy]=edge_at_lo if gy<lo else (edge_at_hi if gy>hi else rows[gy])
        after=" ".join(f"{g}:{rows[g]}" for g in range(lo2-1,hi2+2) if g in rows)
        report.append((fr["id"],kind,base,lo,hi,lo2,hi2,before,after))
        outer = max(p[0] for p in pts) if kind=="east" else 0
        s["points"]=rebuild(kind,rows,y0,y1,outer)
json.dump(d,open(P,"w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
for r in report: print(r[0],r[1],"base",r[2],"bulge",r[3],"..",r[4],"->",r[5],"..",r[6])
print("--- before ---", report[0][7] if report else "")
print("--- after  ---", report[0][8] if report else "")
