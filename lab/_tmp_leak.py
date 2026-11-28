import sys,json
sys.path.insert(0,'lab'); sys.stdout.reconfigure(encoding='utf-8')
import _dress_verify as DV
doc=DV.load_frames(); houses=DV.load_houses()
ids,maps,pairs,tot=DV.analyse(doc,houses)
GW,GH=150,112
# border ring standable per frame
for fid in ids:
    m=maps[fid]
    ring=[(gx,gy) for gx in range(GW) for gy in (0,GH-1)]+[(gx,gy) for gy in range(1,GH-1) for gx in (0,GW-1)]
    st=[c for c in ring if m[c[1]][c[0]]]
    print(fid,'ring_standable=',len(st), st[:40])
# BFS from start
sp=doc['start_pos']; sid=doc['start_frame']
print('start',sp,sid)
m=maps[sid]
s=(int(sp[0]//32),int(sp[1]//32))
print('start cell',s,'free',m[s[1]][s[0]])
from collections import deque
q=deque([s]); seen={s}
while q:
    x,y=q.popleft()
    for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
        nx,ny=x+dx,y+dy
        if 0<=nx<GW and 0<=ny<GH and m[ny][nx] and (nx,ny) not in seen:
            seen.add((nx,ny)); q.append((nx,ny))
border=[c for c in seen if c[0]<=1 or c[0]>=GW-2 or c[1]<=1 or c[1]>=GH-2]
print('reachable',len(seen),'reachable near-border(<=1)',len(border), sorted(border)[:40])
border0=[c for c in seen if c[0]==0 or c[0]==GW-1 or c[1]==0 or c[1]==GH-1]
print('reachable on ring',len(border0), sorted(border0)[:40])
