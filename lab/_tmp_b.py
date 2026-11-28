import json,os,sys,glob
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0,'lab')
import _dress_v4_verify as V4
TILE=32; GW,GH=150,112
cells={k:set(map(tuple,v)) for k,v in json.load(open('lab/_tmp_solid_cells.json')).items()}
union=set().union(*cells.values())
doc=V4.DV.load_frames(); frames=doc['frames']
road=set()
for f in frames:
    for s in f.get('shapes',[]):
        if s.get('road') or '路' in str(s.get('label','')):
            road|=V4.cells_center([s],require_solid=False)
print('road cells',len(road))
hot=set()
for f in frames:
    for h in f.get('hotspots',[]):
        p=h.get('pos') or h.get('at')
        gx,gy=int(p[0])//TILE,int(p[1])//TILE
        for dy in (-1,0,1):
            for dx in (-1,0,1): hot.add((gx+dx,gy+dy))
npc=set()
nd=json.load(open('data/npc.json',encoding='utf-8'))
for n in nd.get('npcs',[]):
    p=n['pos']; gx,gy=int(p[0])//TILE,int(p[1])//TILE
    for dy in (-1,0,1):
        for dx in (-1,0,1): npc.add((gx+dx,gy+dy))
print('hot',len(hot),'npc',len(npc),'npcs',len(nd.get('npcs',[])))
keep0=union|road|hot|npc|{(64,58)}
print('KEEP0',len(keep0))
# Chebyshev dilate
K=set()
for (x,y) in keep0:
    for dy in (-1,0,1):
        for dx in (-1,0,1):
            nx,ny=x+dx,y+dy
            if 0<=nx<GW and 0<=ny<GH: K.add((nx,ny))
print('K',len(K))
def lead_row(y,rev=False):
    n=0
    for k in range(GW):
        gx=(GW-1-k) if rev else k
        if (gx,y) in K: return n
        n+=1
    return n
def lead_col(x):
    n=0
    for k in range(GH):
        gy=GH-1-k
        if (x,gy) in K: return n
        n+=1
    return n
west=[lead_row(y) for y in range(GH)]
east=[lead_row(y,True) for y in range(GH)]
south=[lead_col(x) for x in range(GW)]
print('WEST e(y):')
print(' ',west)
print('EAST s-thick:')
print(' ',east)
print('SOUTH t(x):')
print(' ',south)
print('west rows e==0:',[y for y in range(GH) if west[y]==0])
print('west rows e==1:',[y for y in range(GH) if west[y]==1])
print('east rows ==0:',[y for y in range(GH) if east[y]==0],'==1:',[y for y in range(GH) if east[y]==1])
print('south cols t==0:',[x for x in range(GW) if south[x]==0],'t==1:',[x for x in range(GW) if south[x]==1])
json.dump({'west':west,'east':east,'south':south},open('lab/_tmp_lead.json','w'))
