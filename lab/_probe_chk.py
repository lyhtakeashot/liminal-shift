# -*- coding: utf-8 -*-
import sys, json
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, "lab")
import _v6_reach as R
from collections import deque
fr = {f["id"]: f for f in json.load(open("data/frames.json", encoding="utf-8"))["frames"]}
def grid_at(fid):
    return R.blocked_grid(fr[fid])
gs = {k: grid_at(k) for k in fr}
H, W = len(gs["a1_1926"]), len(gs["a1_1926"][0])
def sample(cell):
    px = cell[0]*32+16; py = cell[1]*32+16
    return max(0,min(H-1,round((py-240)/32))), max(0,min(W-1,round((px-40)/32)))
all5 = [[all(not gs[k][i][j] for k in gs) for j in range(W)] for i in range(H)]
g = gs["a1_1926"]
si, sj = sample([74,58])
seen=[[False]*W for _ in range(H)]; q=deque([(si,sj)]); seen[si][sj]=True
while q:
    i,j=q.popleft()
    for di,dj in ((1,0),(-1,0),(0,1),(0,-1)):
        a,b=i+di,j+dj
        if 0<=a<H and 0<=b<W and not seen[a][b] and not g[a][b]:
            seen[a][b]=True; q.append((a,b))
for cell in ([40,30],[50,30],[64,100],[74,80],[64,86],[88,100]):
    i,j = sample(cell)
    print("cell",cell,"a1blocked",g[i][j],"all5",all5[i][j],"reached",seen[i][j])
