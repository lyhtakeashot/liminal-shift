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
def scan(s,kind,y0,y1):
    pts=[tuple(p) for p in s["points"]]; rows={}
    for gy in range(y0,y1+1):
        rng=range(120,150) if kind=="east" else range(26,-1,-1)
        for gx in rng:
            if inside(gx*S+16,gy*S+16,pts): rows[gy]=gx; break
    return rows
def rebuild(kind,rows,y0,y1,outer):
    out=[[outer if kind=="east" else 0,y0*S]]; prev=None
    for gy in range(y0,y1):
        x=rows.get(gy,prev)
        if x is None: continue
        if prev is None or x!=prev: out.append([x*S,gy*S])
        out.append([x*S,(gy+1)*S]); prev=x
    out.append([outer if kind=="east" else 0,y1*S]); return out
a5=[f for f in d["frames"] if f["id"]=="a5_2026"][0]
def find(fr,kind):
    for s in fr["shapes"]:
        if s.get("label")!="崖": continue
        xs=[p[0] for p in s["points"]]; ys=[p[1] for p in s["points"]]
        xmin,xmax=min(xs),max(xs); w=(xmax-xmin)/S
        if kind=="west" and xmin<=S and w<40: return s,xmax,int(min(ys)//S),int(max(ys)//S)
        if kind=="east" and xmax>=149*S and 10<=w<=20: return s,xmax,int(min(ys)//S),int(max(ys)//S)
    return None
maps={}
for kind,face,jamb in (("west",9,11),("east",135,133)):
    s,xo,y0,y1=find(a5,kind); rows=scan(s,kind,y0,y1)
    for gy in range(48,61):
        if gy in rows: rows[gy]=face
    for gy in (48,49,54,55):
        if gy in rows: rows[gy]=jamb
    maps[kind]=(rows,y0,y1,xo)
    print(kind,"y",y0,y1,"face",face,"jamb",jamb,"sample",[f"{g}:{rows.get(g)}" for g in range(45,61)])
for fr in d["frames"]:
    for kind in ("west","east"):
        rows,y0,y1,xo=maps[kind]
        got=find(fr,kind)
        if not got: print(fr["id"],kind,"MISSING"); continue
        s=got[0]
        s["points"]=rebuild(kind,rows,y0,y1,xo)
json.dump(d,open("data/frames.json","w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
print("unified written")
