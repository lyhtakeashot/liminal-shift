import json,sys,copy
sys.stdout.reconfigure(encoding="utf-8")
S=32; W,H=150,112
base=json.load(open("lab/_arcmask.json"))
def poly_from(mask):
    inside=lambda x,y: 0<=x<W and 0<=y<H and mask[y][x]
    edges={}
    for y in range(H):
        for x in range(W):
            if not mask[y][x]: continue
            if not inside(x,y-1): edges.setdefault((x,y),[]).append((x+1,y))
            if not inside(x+1,y): edges.setdefault((x+1,y),[]).append((x+1,y+1))
            if not inside(x,y+1): edges.setdefault((x+1,y+1),[]).append((x,y+1))
            if not inside(x-1,y): edges.setdefault((x,y+1),[]).append((x,y))
    best=None
    while edges:
        start=next(iter(edges)); loop=[start]; cur=start
        while True:
            nxts=edges.get(cur)
            if not nxts: break
            nxt=nxts.pop()
            if not nxts: del edges[cur]
            if nxt==start: break
            loop.append(nxt); cur=nxt
        if len(loop)>3 and (best is None or len(loop)>len(best)): best=loop
    n=len(best); out=[]
    for i in range(n):
        p0=best[i-1]; p1=best[i]; p2=best[(i+1)%n]
        if (p1[0]-p0[0])*(p2[1]-p1[1])-(p1[1]-p0[1])*(p2[0]-p1[0])!=0: out.append(p1)
    return out
# A：1926/1951/1976 —— 洞口位置是实心岩壁（无黑格）
maskA=copy.deepcopy(base)
for gy in range(50,54):
    maskA[gy][136]=True   # 东
    maskA[gy][9]=True     # 西
# B：2001/2026 —— 洞口是 1 格深黑槽（base 现状）
maskB=base
pA=poly_from(maskA); pB=poly_from(maskB)
print("A 点数",len(pA),"B 点数",len(pB))
d=json.load(open("data/frames.json",encoding="utf-8"))
def mkpoly(pts,note):
    return {"type":"polygon","label":"崖","solid":True,"color":"#5d5346","note":note,
            "points":[[x*S,y*S] for x,y in pts]}
def rect(x0,y0,x1,y1,note):
    return {"type":"polygon","label":"隧道","solid":True,"color":"#000000","note":note,
            "points":[[x0*S,y0*S],[x1*S,y0*S],[x1*S,y1*S],[x0*S,y1*S]]}
for fr in d["frames"]:
    keep=[s for s in fr["shapes"] if s.get("label") not in ("崖","隧道")]
    if fr["id"] in ("a4_2001","a5_2026"):
        keep += [mkpoly(pB,"v65 定稿-洞口黑槽"), rect(136,50,137,54,"v65 隧道口·东"), rect(9,50,10,54,"v65 隧道口·西")]
    else:
        keep += [mkpoly(pA,"v65 定稿-实心岩壁（无洞口）")]
    fr["shapes"]=keep
json.dump(d,open("data/frames.json","w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
print("a1/a2/a3 实心岩壁；a4/a5 黑槽洞口")
