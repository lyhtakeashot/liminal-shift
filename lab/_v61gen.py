import json,sys
sys.stdout.reconfigure(encoding="utf-8")
S=32; W,H=150,112
m=json.load(open("lab/_arcmask.json"))
def get(x,y): return 0<=x<W and 0<=y<H and m[y][x]
# 连通域
seen=[[False]*W for _ in range(H)]
comps=[]
for y in range(H):
    for x in range(W):
        if m[y][x] and not seen[y][x]:
            st=[(x,y)]; seen[y][x]=True; cells=[]
            while st:
                cx,cy=st.pop(); cells.append((cx,cy))
                for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                    nx,ny=cx+dx,cy+dy
                    if get(nx,ny) and not seen[ny][nx]:
                        seen[ny][nx]=True; st.append((nx,ny))
            comps.append(cells)
comps.sort(key=len,reverse=True)
print("连通域:",[len(c) for c in comps[:5]])
def trace(cells):
    """沿格边界追踪外轮廓，返回格角点列表（逆时针）"""
    cs=set(cells)
    # 找起始：最上、最左的格；其左上角出发向右
    sx,sy=min(cells,key=lambda t:(t[1],t[0]))
    start=(sx,sy); cur=(sx,sy); d=(1,0)  # 方向 右
    pts=[(sx,sy)]
    def inside(p): return p in cs
    for _ in range(4*len(cells)+16):
        cx,cy=cur; dx,dy=d
        # 走一步到下一个角点
        nx,ny=cx+dx, cy+dy
        # 转向规则：优先右转（保持贴边）
        cands=[(0,1),(-1,0)] if (dx,dy)==(1,0) else \
              [( -1,0),(0,-1)] if (dx,dy)==(0,1) else \
              [(0,-1),(1,0)] if (dx,dy)==(-1,0) else [(1,0),(0,1)]
        # 简化：用 Moore 追踪（8 邻域）
        pass
    return pts
# Moore 轮廓追踪
def moore(comp):
    cs=set(comp)
    s=min(comp,key=lambda t:(t[1],t[0]))
    # 从起始格出发，顺时针沿外边界（移动格）
    dirs=[(0,-1),(1,0),(0,1),(-1,0)]  # N,E,S,W
    cur=s; d=0; contour=[s]; prev=s
    for _ in range(8*len(comp)+32):
        moved=False
        for k in range(-1,7):
            nd=(d+k)%4
            nx,ny=cur[0]+dirs[nd][0],cur[1]+dirs[nd][1]
            if (nx,ny) in cs:
                # 检查是否会产生对角泄漏：不允许斜向穿越
                if k>=2:
                    ax,ay=cur[0]+dirs[(d+1)%4][0],cur[1]+dirs[(d+1)%4][1]
                    if (ax,ay) in cs: continue
                cur=(nx,ny); d=nd; contour.append(cur); moved=True; break
        if not moved: break
        if cur==s and len(contour)>3: break
    return contour
# 用更稳的办法：直接按行区间构造"台阶多边形"，但每个连通域单独一条，且区间可多个
def poly_of_comp(comp):
    cs=set(comp)
    cols={}
    for x,y in comp: cols.setdefault(x,[]).append(y)
    ys=sorted({y for x,y in comp})
    # 按行取连续区间，逐段生成路径：对每行从左到右写区间
    segs={}
    for y in ys:
        xs=sorted(x for x,yy in comp if yy==y)
        iv=[]; i=0
        while i<len(xs):
            j=i
            while j+1<len(xs) and xs[j+1]==xs[j]+1: j+=1
            iv.append((xs[i],xs[j])); i=j+1
        segs[y]=iv
    # 生成多边形：沿上边界走，逐行
    pts=[]
    for y in ys:
        for a,b in segs[y]:
            pts.append((a,y)); pts.append((b+1,y))
    # 下行
    for y in reversed(ys):
        for a,b in reversed(segs[y]):
            pts.append((b+1,y+1)); pts.append((a,y+1))
    # 去除共线点
    out=[]
    n=len(pts)
    for i in range(n):
        p0=pts[i-1]; p1=pts[i]; p2=pts[(i+1)%n]
        cross=(p1[0]-p0[0])*(p2[1]-p1[1])-(p1[1]-p0[1])*(p2[0]-p1[0])
        if cross!=0: out.append(p1)
    return out
polys=[]
for idx,c in enumerate(comps):
    if len(c)<40: continue
    pts=poly_of_comp(c)
    polys.append({"type":"polygon","label":"崖","solid":True,"color":"#5d5346",
        "note":"v61 定稿恢复-%d"%idx,"points":[[x*S,y*S] for x,y in pts]})
print("多边形:",[(p["note"],len(p["points"]),len(json.dumps(p))) for p in polys])
json.dump(polys,open("lab/_v61_polys.json","w",encoding="utf-8"),ensure_ascii=False)
