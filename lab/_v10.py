import sys,json,math
sys.stdout.reconfigure(encoding="utf-8")
P="data/frames.json"
d=json.load(open(P,encoding="utf-8"))
S=32; GW=150; GH=112
R=14.0

def inpoly(px,py,pts):
    c=False;n=len(pts)
    for i in range(n):
        x1,y1=pts[i];x2,y2=pts[(i+1)%n]
        if ((y1>py)!=(y2>py)) and (px<(x2-x1)*(py-y1)/(y2-y1)+x1): c=not c
    return c

def shape_cells(s):
    t=s.get("type")
    if t=="rect":
        x,y,w,h=s["rect"]; return (x//S,(y)//S,(x+w-1)//S,(y+h-1)//S)
    return None

def covered_px(s,px,py):
    t=s.get("type")
    if t=="rect":
        x,y,w,h=s["rect"]; return x<=px<x+w and y<=py<y+h
    if t=="polygon":
        return inpoly(px,py,[(p[0],p[1]) for p in s["points"]])
    if t=="circle":
        cx,cy=s["center"]; r=s.get("radius",0)
        return (px-cx)**2+(py-cy)**2<=r*r
    return False

def is_road(s):
    lab=str(s.get("label","") or "")
    return bool(s.get("road")) or ("路" in lab) or ("车道" in lab)

def build(fr):
    solid=set(); road=set()
    for s in fr["shapes"]:
        if s.get("label")=="崖": continue
        if is_road(s):
            for gx in range(GW):
                for gy in range(GH):
                    if covered_px(s,gx*S+16,gy*S+16): road.add((gx,gy))
            continue
        if not s.get("solid"): continue
        for gx in range(GW):
            for gy in range(GH):
                if covered_px(s,gx*S+16,gy*S+16): solid.add((gx,gy))
    # 实心膨胀 2 格（近似 lot+2，保护院子与房屋）
    grown=set(solid)
    for (gx,gy) in solid:
        for dx in range(-2,3):
            for dy in range(-2,3):
                x,y=gx+dx,gy+dy
                if 0<=x<GW and 0<=y<GH: grown.add((x,y))
    prot=set()
    for k in ("hotspots","hearsay"):
        for h in fr.get(k,[]) or []:
            at=h.get("at") or h.get("pos")
            if at:
                hx,hy=int(at[0]//S),int(at[1]//S)
                for dx in range(-1,2):
                    for dy in range(-1,2): prot.add((hx+dx,hy+dy))
    for n in fr.get("npcs",[]) or []:
        p=n.get("pos")
        if p:
            nx,ny=int(p[0]//S),int(p[1]//S)
            for dx in range(-1,2):
                for dy in range(-1,2): prot.add((nx+dx,ny+dy))
    sp=fr.get("start") or fr.get("start_pos")
    if sp:
        sx,sy=int(sp[0]//S),int(sp[1]//S)
        for dx in range(-1,2):
            for dy in range(-1,2): prot.add((sx+dx,sy+dy))
    stone=set()
    for gx in range(GW):
        for gy in range(GH):
            if not (gx<=12 and gy>=8) and not (gx>=136 and gy>=5) and not (gy>=90): continue
            c=(gx,gy)
            if c in grown or c in road or c in prot: continue
            # 内角凹弧：以角点为圆心挖掉 R 内的石头
            if (gx-13)**2+(gy-90)**2 <= R*R: continue
            if (gx-136)**2+(gy-90)**2 <= R*R: continue
            stone.add(c)
    return stone

def polys(stone):
    out=[]
    # 逐行合并成矩形，再纵向合并同宽同位的
    rows={}
    for (gx,gy) in stone: rows.setdefault(gy,[]).append(gx)
    rects=[]
    for gy,xs in rows.items():
        xs.sort(); i=0
        while i<len(xs):
            j=i
            while j+1<len(xs) and xs[j+1]==xs[j]+1: j+=1
            rects.append([xs[i],gy,xs[j]-xs[i]+1,1]); i=j+1
    # 纵向合并
    rects.sort(key=lambda r:(r[0],r[2],r[1]))
    merged=[]
    used=[False]*len(rects)
    for i,r in enumerate(rects):
        if used[i]: continue
        x,y,w,h=r
        for j in range(i+1,len(rects)):
            if used[j]: continue
            x2,y2,w2,h2=rects[j]
            if x2==x and w2==w and y2==y+h:
                h+=h2; used[j]=True
        merged.append([x,y,w,h])
    return merged

def fmt(rects):
    body=[]
    for (x,y,w,h) in rects:
        pts=[[x*S,y*S],[(x+w)*S,y*S],[(x+w)*S,(y+h)*S],[x*S,(y+h)*S]]
        p=",\n".join('            [%d, %d]'%(a,b) for a,b in pts)
        body.append('        {\n          "type": "polygon",\n          "points": [\n'+p+
          '\n          ],\n          "solid": true,\n          "label": "崖",\n'
          '          "color": "#5d5346",\n          "note": "v10 山体重算（带内角凹弧 R14）"\n        }')
    return ",\n".join(body)

# 文本级替换：删掉所有 label 崖 的块，在第一个被删位置插入新块
raw=open(P,encoding="utf-8").read()
mappings=[]
for fr in d["frames"]:
    st=build(fr)
    mappings.append((fr["id"],fmt(polys(st)),len(st),len(polys(st))))

# 按顺序重建文件：用 json 重组会毁格式，这里按帧顺序文本替换
import re
def replace_cliffs(text, newblocks):
    # 找到每个帧对象里的崖块并替换
    out=[];idx=0;k=0
    while True:
        i=text.find('\n        {',idx)
        if i<0: out.append(text[idx:]);break
        j=text.find('\n        }',i)+len('\n        }')
        blk=text[i:j]
        if '"label": "崖"' in blk:
            out.append(text[idx:i])
            # 只为该帧的第一个崖块插入全部新块，其余崖块删除
            if k<len(newblocks) and (k==0 or newblocks[k]=="@skip"):
                pass
            out.append("__CLIFF__")
            idx=j
            continue
        out.append(text[idx:j]); idx=j
    return "".join(out)

# 更简单：按帧切分（以 "id": "aX_YYYY" 出现为界），逐帧替换
ids=["a1_1926","a2_1951","a3_1976","a4_2001","a5_2026"]
parts=[]
prev=0
pos=[raw.find('"id": "%s"'%i) for i in ids]
for n,i in enumerate(ids):
    start=pos[n]; end=pos[n+1] if n+1<len(ids) else len(raw)
    seg=raw[start:end]
    newblock=mappings[n][1]
    # 删除 seg 内所有崖块
    res=[];idx=0;inserted=False
    while True:
        a=seg.find('\n        {',idx)
        if a<0: res.append(seg[idx:]);break
        b=seg.find('\n        }',a)+len('\n        }')
        blk=seg[a:b]
        res.append(seg[idx:a])
        if '"label": "崖"' in blk:
            if not inserted:
                res.append("\n"+newblock); inserted=True
            else:
                # 删除时把前面的逗号处理掉
                if res and res[-1].rstrip().endswith(","):
                    res[-1]=res[-1].rstrip()[:-1]
            idx=b
            # 跳过可能的尾逗号
            continue
        res.append(blk); idx=b
    parts.append("".join(res))
newtext="".join(parts)
try:
    dd=json.loads(newtext); ok=True
except Exception as e:
    ok=False; print("JSON FAIL",e)
if ok:
    open(P,"w",encoding="utf-8",newline="\n").write(newtext)
    for (i,s,nc,nr) in mappings: print(i,"cells",nc,"poly",nr)
