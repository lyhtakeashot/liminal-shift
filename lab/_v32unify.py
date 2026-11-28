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
def rebuild(kind,rows,y0,y1,outer):
    out=[[outer if kind=="east" else 0,y0*S]]; prev=None
    for gy in range(y0,y1):
        x=rows.get(gy,prev)
        if x is None: continue
        if prev is None or x!=prev: out.append([x*S,gy*S])
        out.append([x*S,(gy+1)*S]); prev=x
    out.append([outer if kind=="east" else 0,y1*S]); return out
W_FACE=9; E_FACE=135; JAMB=2
for fr in d["frames"]:
    for s in fr["shapes"]:
        if s.get("label")!="崖": continue
        pts=[tuple(p) for p in s["points"]]; xs=[p[0] for p in pts]; ys=[p[1] for p in pts]
        xmin,xmax=min(xs),max(xs); w=(xmax-xmin)/S
        kind=None
        if xmin<=S and w<40: kind="west"
        elif xmax>=149*S and 10<=w<=20: kind="east"
        if kind is None: continue
        y0=int(min(ys)//S); y1=int(max(ys)//S); rows={}
        for gy in range(y0,y1+1):
            rng=range(120,150) if kind=="east" else range(26,-1,-1)
            for gx in rng:
                if inside(gx*S+16,gy*S+16,pts): rows[gy]=gx; break
        face = E_FACE if kind=="east" else W_FACE
        for gy in range(48,61):
            if gy in rows: rows[gy]=face
        for gy in (48,49,54,55):
            if gy in rows: rows[gy]=face+JAMB if kind=="east" else face+JAMB
        s["points"]=rebuild(kind,rows,y0,y1,xmax if kind=="east" else 0)
        print(fr["id"],kind,"unified face",face)
json.dump(d,open("data/frames.json","w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)

# verify tunnel-region cell equality
d=json.load(open("data/frames.json",encoding="utf-8"))
def cells(fr,x0,x1):
    out=set()
    for s in fr["shapes"]:
        if not s.get("solid"): continue
        if "rect" in s:
            x,y,w2,h=s["rect"]
            for gx in range(int(x//S),int((x+w2-1)//S)+1):
                for gy in range(int(y//S),int((y+h-1)//S)+1): out.add((gx,gy))
        elif "points" in s:
            xs=[p[0] for p in s["points"]]; ys=[p[1] for p in s["points"]]
            for gx in range(max(x0,int(min(xs)//S)),min(x1,int(max(xs)//S))+1):
                for gy in range(40,66):
                    if inside(gx*S+16,gy*S+16,s["points"]): out.add((gx,gy))
    return out
ref=None
for fr in d["frames"]:
    w=cells(fr,0,20); e=cells(fr,130,150)
    if ref is None: ref=(w,e); print(fr["id"],"west",len(w),"east",len(e))
    else: print(fr["id"],"west",len(w),len(w^ref[0]),"east",len(e),len(e^ref[1]))
