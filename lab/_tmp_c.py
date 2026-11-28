import json,sys
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0,'lab')
import _dress_v4_verify as V4
TILE=32;GW,GH=150,112
cells={k:set(map(tuple,v)) for k,v in json.load(open('lab/_tmp_solid_cells.json')).items()}
union=set().union(*cells.values())
doc=V4.DV.load_frames();frames=doc['frames']
road=set()
for f in frames:
    for s in f.get('shapes',[]):
        if s.get('road') or '路' in str(s.get('label','')): road|=V4.cells_center([s],require_solid=False)
hot=set(); hotpts=[]
for f in frames:
    for h in f.get('hotspots',[]):
        p=h.get('pos') or h.get('at'); gx,gy=int(p[0])//TILE,int(p[1])//TILE; hotpts.append((f['id'],h.get('title'),gx,gy))
        for dy in(-1,0,1):
            for dx in(-1,0,1): hot.add((gx+dx,gy+dy))
npc=set()
for n in json.load(open('data/npc.json',encoding='utf-8'))['npcs']:
    p=n['pos'];gx,gy=int(p[0])//TILE,int(p[1])//TILE
    for dy in(-1,0,1):
        for dx in(-1,0,1): npc.add((gx+dx,gy+dy))
keep0=union|road|hot|npc|{(64,58)}
print('(1,y) in KEEP0 for y13..36:',[y for y in range(13,37) if (1,y) in keep0])
print('(1,y) in union for y13..36:',[y for y in range(13,37) if (1,y) in union])
for y in range(12,40):
    print(y,'gx0:',(0,y) in union,'gx1:',(1,y) in union,'K:',(1,y) in keep0,'| gx2..4:',[(gx,y) in union for gx in range(2,6)])
print('hotspots near west:')
for t in hotpts:
    if t[2]<6: print('  ',t)
