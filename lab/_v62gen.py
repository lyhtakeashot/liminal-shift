import json,sys
sys.stdout.reconfigure(encoding="utf-8")
S=32; W,H=150,112
m=json.load(open("lab/_arcmask.json"))
inside=lambda x,y: 0<=x<W and 0<=y<H and m[y][x]
edges={}   # start -> list of end
for y in range(H):
    for x in range(W):
        if not m[y][x]: continue
        if not inside(x,y-1): edges.setdefault((x,y),[]).append((x+1,y))
        if not inside(x+1,y): edges.setdefault((x+1,y),[]).append((x+1,y+1))
        if not inside(x,y+1): edges.setdefault((x+1,y+1),[]).append((x,y+1))
        if not inside(x-1,y): edges.setdefault((x,y+1),[]).append((x,y))
loops=[]
while edges:
    start=next(iter(edges))
    loop=[start]; cur=start
    while True:
        nxts=edges.get(cur)
        if not nxts: break
        nxt=nxts.pop()
        if not nxts: del edges[cur]
        if nxt==start: break
        loop.append(nxt); cur=nxt
    if len(loop)>3: loops.append(loop)
loops.sort(key=len,reverse=True)
print("闭合环:",[len(l) for l in loops[:4]])
# 去共线
def simplify(loop):
    out=[]
    n=len(loop)
    for i in range(n):
        p0=loop[i-1]; p1=loop[i]; p2=loop[(i+1)%n]
        if (p1[0]-p0[0])*(p2[1]-p1[1])-(p1[1]-p0[1])*(p2[0]-p1[0])!=0: out.append(p1)
    return out
polys=[]
for i,l in enumerate(loops):
    if len(l)<40: continue
    pts=simplify(l)
    polys.append({"type":"polygon","label":"崖","solid":True,"color":"#5d5346",
        "note":"v62 定稿-%d"%i,"points":[[x*S,y*S] for x,y in pts]})
print("多边形:",[(p["note"],len(p["points"])) for p in polys])
json.dump(polys,open("lab/_v62_polys.json","w",encoding="utf-8"),ensure_ascii=False)
