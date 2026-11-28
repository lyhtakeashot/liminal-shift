import json,sys
sys.stdout.reconfigure(encoding="utf-8")
S=32
mask=json.load(open("lab/_arcmask.json"))
def intervals(y):
    row=mask[y]; iv=[]; i=0
    while i<150:
        if row[i]:
            j=i
            while j<150 and row[j]: j+=1
            iv.append((i,j-1)); i=j
        else: i+=1
    return iv
def staircase(rows, kind):
    """kind='west' 取以 0 开头的区间右端；'east' 取以 149 结尾的区间左端"""
    pts=[]
    for y in rows:
        iv=intervals(y)
        v=None
        for a,b in iv:
            if kind=="west" and a==0: v=b
            if kind=="east" and b==149: v=a
        if v is None: continue
        pts.append((y,v))
    if not pts: return []
    poly=[]; poly.append((0,pts[0][0]))
    prev=None
    for y,v in pts:
        if prev is not None and v!=prev:
            # 竖直台阶：先到 (prev, y) 再到 (v, y)
            poly.append((prev,y) if kind=="west" else (prev,y))
        poly.append((v,y))
        prev=v
    poly.append((prev,pts[-1][0]+1))
    poly.append((0,pts[-1][0]+1) if kind=="west" else (149,pts[-1][0]+1))
    return poly
rows_w=[y for y in range(112) if intervals(y) and intervals(y)[0][0]==0]
rows_e=[y for y in range(112) if intervals(y) and intervals(y)[-1][1]==149]
# 南带整幅行
rows_full=[y for y in range(112) if intervals(y)==[(0,149)]]
rows_w=[y for y in rows_w if y not in rows_full]
rows_e=[y for y in rows_e if y not in rows_full]
polys=[]
def mk(rows,kind,note):
    pts=[]
    for y in rows:
        iv=intervals(y); v=None
        for a,b in iv:
            if kind=="west" and a==0: v=(a,b)
            if kind=="east" and b==149: v=(a,b)
        if v: pts.append((y,v))
    if not pts: return None
    out=[]
    if kind=="west":
        out.append([0,pts[0][0]])
        prev=pts[0][1][1]+1
        out.append([prev,pts[0][0]])
        for y,(a,b) in pts[1:]:
            if b+1!=prev:
                out.append([prev,y]); out.append([b+1,y]); prev=b+1
        out.append([prev,pts[-1][0]+1]); out.append([0,pts[-1][0]+1])
    else:
        out.append([149,pts[0][0]])
        prev=pts[0][1][0]
        out.append([prev,pts[0][0]])
        for y,(a,b) in pts[1:]:
            if a!=prev:
                out.append([prev,y]); out.append([a,y]); prev=a
        out.append([prev,pts[-1][0]+1]); out.append([149,pts[-1][0]+1])
    return {"type":"polygon","label":"崖","solid":True,"color":"#5d5346",
            "note":note,"points":[[round(x*S),round(y*S)] for x,y in out]}
w=mk(rows_w,"west","v60 恢复定稿·西带")
e=mk(rows_e,"east","v60 恢复定稿·东带+东南弧")
for p in (w,e):
    if p: polys.append(p)
if rows_full:
    y0,y1=rows_full[0],rows_full[-1]+1
    polys.append({"type":"polygon","label":"崖","solid":True,"color":"#5d5346",
        "note":"v60 恢复定稿·南带","points":[[0,y0*S],[150*S,y0*S],[150*S,y1*S],[0,y1*S]]})
# 西南弧独立块（rows 88..90 从 x10 起）
sw=[]
for y in range(86,94):
    iv=intervals(y)
    for a,b in iv:
        if a>=9 and b<140: sw.append((y,a,b))
if sw:
    ys=[t[0] for t in sw]; y0,y1=min(ys),max(ys)+1
    pts=[[min(t[1] for t in sw),y0*S]]
    for y in range(y0,y1):
        cand=[t for t in sw if t[0]==y]
        if cand: pts.append([cand[0][2]+1,y*S])
    polys.append({"type":"polygon","label":"崖","solid":True,"color":"#5d5346",
        "note":"v60 恢复定稿·西南弧","points":[[round(p[0]*S) if isinstance(p[0],float) else p[0]*S,round(p[1]*S) if isinstance(p[1],float) else p[1]*S] for p in pts]})
print("生成多边形:",[(p["note"],len(p["points"])) for p in polys])
json.dump(polys,open("lab/_v60_polys.json","w",encoding="utf-8"),ensure_ascii=False)
