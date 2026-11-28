import sys,json,re,math
sys.stdout.reconfigure(encoding="utf-8")
P="data/frames.json"
raw=open(P,encoding="utf-8").read()
d=json.loads(raw)
S=32;GW=150;GH=112;R=14.0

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

def build(fr):
    solid=set();road=set()
    for s in fr["shapes"]:
        if s.get("label")=="崖": continue
        if isroad(s):
            for gx in range(GW):
                for gy in range(GH):
                    if cov(s,gx*S+16,gy*S+16): road.add((gx,gy))
            continue
        if not s.get("solid"): continue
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
    for h in (fr.get("hotspots") or []):
        at=h.get("at")
        if at:
            hx,hy=int(at[0]//S),int(at[1]//S)
            for dx in (-1,0,1):
                for dy in (-1,0,1): prot.add((hx+dx,hy+dy))
    for h in (fr.get("hearsay") or []):
        at=h.get("at")
        if at:
            hx,hy=int(at[0]//S),int(at[1]//S)
            for dx in (-1,0,1):
                for dy in (-1,0,1): prot.add((hx+dx,hy+dy))
    for k in ("npcs","npc"):
        for n in (fr.get(k) or []):
            p=n.get("pos")
            if p:
                nx,ny=int(p[0]//S),int(p[1]//S)
                for dx in (-1,0,1):
                    for dy in (-1,0,1): prot.add((nx+dx,ny+dy))
    sp=fr.get("start_pos") or fr.get("start")
    if sp:
        sx,sy=int(sp[0]//S),int(sp[1]//S)
        for dx in (-1,0,1):
            for dy in (-1,0,1): prot.add((sx+dx,sy+dy))
    stone=set()
    for gx in range(GW):
        for gy in range(GH):
            band = (gx<=12 and gy>=8) or (gx>=136 and gy>=5) or (gy>=90)
            if not band: continue
            c=(gx,gy)
            if c in grown or c in road or c in prot: continue
            if (gx-13)**2+(gy-90)**2 <= R*R: continue
            if (gx-136)**2+(gy-90)**2 <= R*R: continue
            stone.add(c)
    return stone

def to_rects(stone):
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
    return out

def emit(rects):
    blocks=[]
    for (x,y,w,h) in rects:
        pts=[[x*S,y*S],[(x+w)*S,y*S],[(x+w)*S,(y+h)*S],[x*S,(y+h)*S]]
        p=",\n".join('            [%d, %d]'%(a,b) for a,b in pts)
        blocks.append('        {\n          "type": "polygon",\n          "points": [\n'+p+
          '\n          ],\n          "solid": true,\n          "label": "崖",\n'
          '          "color": "#5d5346",\n          "note": "v10 山体重算" \n        }')
    return ",\n".join(blocks)

# 逐帧替换：删崖块 → 在 shapes 数组开头插入新块
ids=["a1_1926","a2_1951","a3_1976","a4_2001","a5_2026"]
poss=[raw.find('"id": "%s"'%i) for i in ids]
assert all(p>0 for p in poss), poss
segs=[];prev=0
for n,pid in enumerate(poss):
    end=poss[n+1] if n+1<len(poss) else len(raw)
    segs.append([prev,end]); prev=end
out=[raw[:poss[0]]]
BLOCK=re.compile(r'\{\s*"type": "polygon",\s*"points": \[.*?\],\s*"solid": true,\s*"label": "崖".*?\}',re.S)
RECT=re.compile(r'\{\s*"type": "rect",\s*"rect": \[.*?\],\s*"solid": true,\s*"label": "崖".*?\}',re.S)
stats=[]
for n,fr in enumerate(d["frames"]):
    a,b=segs[n]
    seg=raw[a:b]
    st=build(fr); rr=to_rects(st); nb=emit(rr)
    seg=BLOCK.sub("",seg); seg=RECT.sub("",seg)
    seg=re.sub(r',(\s*\n\s*)\]', r'\1]', seg)   # 去尾逗号
    seg=re.sub(r'(\})\s*,\s*,', r'\1,', seg)
    k=seg.find('"shapes": [')
    assert k>0, fr["id"]
    kk=k+len('"shapes": [')
    seg=seg[:kk]+"\n"+nb+","+seg[kk:]
    out.append(seg)
    stats.append((fr["id"],len(st),len(rr)))
newtext="".join(out)
try:
    json.loads(newtext)
except Exception as e:
    print("FAIL",e); raise SystemExit(1)
open(P,"w",encoding="utf-8",newline="\n").write(newtext)
for s in stats: print(s)
