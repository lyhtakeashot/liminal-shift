# -*- coding: utf-8 -*-
import sys, json, os
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, "lab")
import _v6_reach as R
from collections import deque
fr = {f["id"]: f for f in json.load(open("data/frames.json", encoding="utf-8"))["frames"]}
f = fr["a1_1926"]
g = R.blocked_grid(f)
H, W = len(g), len(g[0])
# start: 出生点 (74,58) -> 找最近的采样格
def idx(px, py):
    return (round((py-240)/32), round((px-40)/32))
sx, sy = 74*32+16, 58*32+16
si, sj = idx(sx, sy)
si = max(0,min(H-1,si)); sj = max(0,min(W-1,sj))
seen=[[False]*W for _ in range(H)]
q=deque([(si,sj)]); seen[si][sj]=True; n=0
while q:
    i,j=q.popleft(); n+=1
    for di,dj in ((1,0),(-1,0),(0,1),(0,-1)):
        a,b=i+di,j+dj
        if 0<=a<H and 0<=b<W and not seen[a][b] and not g[a][b]:
            seen[a][b]=True; q.append((a,b))
print("main component =", n, " of free cells =", sum(1 for i in range(H) for j in range(W) if not g[i][j]))
for name,(ci,cj) in {"北村[40,30]":(30,40),"南崖[64,100]":(100,64),"老井":(28,65),"超市工地":(36,90)}.items():
    if 0<=ci<H and 0<=cj<W:
        print(name, "blocked=", g[ci][cj], "reached=", seen[ci][cj])
