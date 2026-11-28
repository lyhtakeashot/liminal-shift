import json,sys
sys.stdout.reconfigure(encoding="utf-8")
S=32
d=json.load(open("data/frames.json",encoding="utf-8"))
def inside(px,py,pts):
    c=False; n=len(pts); j=n-1
    for i in range(n):
        xi,yi=pts[i]; xj,yj=pts[j]
        if ((yi>py)!=(yj>py)) and (px<(xj-xi)*(py-yi)/(yj-yi)+xi): c=not c
        j=i
    return c
def cells(fr):
    out=set()
    for s in fr["shapes"]:
        if not s.get("solid"): continue
        if "rect" in s:
            x,y,w,h=s["rect"]
            for gx in range(int(x//S),int((x+w-1)//S)+1):
                for gy in range(int(y//S),int((y+h-1)//S)+1): out.add((gx,gy))
        elif "points" in s:
            xs=[p[0] for p in s["points"]]; ys=[p[1] for p in s["points"]]
            for gx in range(int(min(xs)//S),int(max(xs)//S)+1):
                for gy in range(int(min(ys)//S),int(max(ys)//S)+1):
                    if inside(gx*S+16,gy*S+16,s["points"]): out.add((gx,gy))
    return out
base=None
for fr in d["frames"]:
    c=cells(fr)
    if base is None: base=c; print(fr["id"],len(c))
    else: print(fr["id"],len(c),"diff_vs_first",len(c^base))
for fr in d["frames"]:
    for s in fr["shapes"]:
        if s.get("label")!="崖": continue
        pts=[tuple(p) for p in s["points"]]; xs=[p[0] for p in pts]
        if not (min(xs)<=S and max(xs)<40*S): continue
        ys=[p[1] for p in pts]; y0=int(min(ys)//S); y1=int(max(ys)//S); rows={}
        for gy in range(y0,y1+1):
            for gx in range(26,-1,-1):
                if inside(gx*S+16,gy*S+16,pts): rows[gy]=gx; break
        print(fr["id"],"west before",[f"{g}:{rows.get(g)}" for g in range(46,58)])
        for gy in (48,49,54,55):
            if gy in rows: rows[gy]=11
        print(fr["id"],"west after ",[f"{g}:{rows.get(g)}" for g in range(46,58)])
        out=[[0,y0*S]]; prev=None
        for gy in range(y0,y1):
            x=rows.get(gy,prev)
            if x is None: continue
            if prev is None or x!=prev: out.append([x*S,gy*S])
            out.append([x*S,(gy+1)*S]); prev=x
        out.append([0,y1*S]); s["points"]=out
json.dump(d,open("data/frames.json","w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
d=json.load(open("data/frames.json",encoding="utf-8"))
print("--- after ---")
base=None
for fr in d["frames"]:
    c=cells(fr)
    if base is None: base=c; print(fr["id"],len(c))
    else: print(fr["id"],len(c),"diff",len(c^base))
