import sys,json
sys.stdout.reconfigure(encoding="utf-8")
P="data/frames.json"
d=json.load(open(P,encoding="utf-8"))
S=32;GW=150;GH=112;R=9.0

def inpoly(px,py,pts):
    c=False;n=len(pts)
    for i in range(n):
        x1,y1=pts[i];x2,y2=pts[(i+1)%n]
        if ((y1>py)!=(y2>py)) and (px<(x2-x1)*(py-y1)/(y2-y1)+x1): c=not c
    return c
def cov(s,px,py):
    t=s.get("type")
    if t=="rect":
        x,y,w,h=s["rect"];return x<=px<x+w and y<=py<y+h
    if t=="polygon": return inpoly(px,py,[(p[0],p[1]) for p in s["points"]])
    if t=="circle":
        cx,cy=s["center"];r=s.get("radius",0);return (px-cx)**2+(py-cy)**2<=r*r
    return False
def isroad(s):
    lab=str(s.get("label","") or "")
    return bool(s.get("road")) or ("路" in lab)

stats=[]
for fr in d["frames"]:
    solid=set();road=set()
    for s in fr["shapes"]:
        if s.get("label")=="崖": continue
        if isroad(s):
            for gx in range(GW):
                for gy in range(GH):
                    if cov(s,gx*S+16,gy*S+16): road.add((gx,gy))
            continue
        if not s.get("solid"): continue
        if str(s.get("type")) != "house": continue
        for gx in range(GW):
            for gy in range(GH):
                if cov(s,gx*S+16,gy*S+16): solid.add((gx,gy))
    grown=set(solid)
    for (gx,gy) in solid:
        for dx in (-2,-1,0,1,2):
            for dy in (-2,-1,0,1,2):
                x,y=gx+dx,gy+dy
                if 0<=x<GW and 0<=y<GH: grown.add((x,y))
    prot=set()
    for key in ("hotspots","hearsay"):
        for h in (fr.get(key) or []):
            at=h.get("at")
            if at:
                hx,hy=int(at[0]//S),int(at[1]//S)
                for dx in (-1,0,1):
                    for dy in (-1,0,1): prot.add((hx+dx,hy+dy))
    for n in (fr.get("npcs") or []):
        p=n.get("pos")
        if p:
            nx,ny=int(p[0]//S),int(p[1]//S)
            for dx in (-1,0,1):
                for dy in (-1,0,1): prot.add((nx+dx,ny+dy))
    sp=fr.get("start_pos")
    if sp:
        sx,sy=int(sp[0]//S),int(sp[1]//S)
        for dx in (-1,0,1):
            for dy in (-1,0,1): prot.add((sx+dx,sy+dy))
    stone=set()
    for gx in range(GW):
        for gy in range(GH):
            if not ((gx<=12 and gy>=8) or (gx>=136 and gy>=5) or (gy>=90)): continue
            if (gx,gy) in grown: continue
            if gx>=13 and gy>=90 and (gx-13)**2+(gy-90)**2<=R*R: continue
            if gx<=136 and gy>=90 and (gx-136)**2+(gy-90)**2<=R*R: continue
            stone.add((gx,gy))
    rows={}
    for (gx,gy) in stone: rows.setdefault(gy,[]).append(gx)
    rects=[]
    for gy,xs in rows.items():
        xs.sort();i=0
        while i<len(xs):
            j=i
            while j+1<len(xs) and xs[j+1]==xs[j]+1: j+=1
            rects.append([xs[i],gy,xs[j]-xs[i]+1,1]);i=j+1
    rects.sort(key=lambda r:(r[0],r[2],r[1]))
    out=[];used=[False]*len(rects)
    for i,r in enumerate(rects):
        if used[i]:continue
        x,y,w,h=r
        for j in range(i+1,len(rects)):
            if used[j]:continue
            x2,y2,w2,h2=rects[j]
            if x2==x and w2==w and y2==y+h: h+=h2;used[j]=True
        out.append((x,y,w,h))
    news=[]
    for (x,y,w,h) in out:
        news.append({"type":"polygon",
                     "points":[[x*S,y*S],[(x+w)*S,y*S],[(x+w)*S,(y+h)*S],[x*S,(y+h)*S]],
                     "solid":True,"label":"崖","color":"#5d5346","note":"v10 山体重算"})
    fr["shapes"]=[s for s in fr["shapes"] if s.get("label")!="崖"]+news
    stats.append((fr["id"],len(stone),len(news)))
json.dump(d,open(P,"w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
for s in stats: print(s)
