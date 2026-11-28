# -*- coding: utf-8 -*-
import sys
sys.path.insert(0,'lab')
from _dress_verify import *
frames=load_frames(); houses=load_houses(); TILE=32; GW,GH=150,112

def nohouse_rects(f):
    out=[]
    for sd in f['shapes']:
        if sd.get('type')=='house' or not bool(sd.get('solid',False)): continue
        t=sd['type']
        if t=='rect':
            r=sd['rect']; out.append((float(r[0]),float(r[1]),float(r[2]),float(r[3])))
        elif t=='circle':
            c=sd['center']; rr=float(sd['radius']); out.append((c[0]-rr,c[1]-rr,2*rr,2*rr))
        elif t=='polygon':
            out.extend(polygon_rects(sd['points']))
    return out

ids=[f['id'] for f in frames['frames']]
maps={}
for f in frames['frames']:
    r=nohouse_rects(f)
    maps[f['id']]=frame_freemap(r)
    print(f['id'],'nohouse solid tiles', sum(1 for row in maps[f['id']] for v in row if not v))
print()
tot=0
for a in ids:
    for b in ids:
        if a==b: continue
        n=sum(1 for gy in range(GH) for gx in range(GW) if maps[a][gy][gx] and not maps[b][gy][gx])
        if n: print(a,'->',b,n)
        tot+=n
print('NO_HOUSE_MISMATCH',tot)

# detail a1 -> a4
a='a1_1926'; b='a4_2001'
cells=[(gx,gy) for gy in range(GH) for gx in range(GW) if maps[a][gy][gx] and not maps[b][gy][gx]]
print('a1->a4 cells',cells)
for c in cells:
    print(' cell',c,'px',(c[0]*32+16,c[1]*32+16))