import json,sys
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0,'lab')
import _dress_v4_verify as V4
TILE=32
doc=json.load(open('data/frames.json',encoding='utf-8'))
WZ={(x,y) for x in (0,1) for y in (46,47,50,51,52,53)}
EZ={(x,y) for x in (148,149) for y in (46,47,50,51,52,53)}
SZ={(x,y) for x in range(62,66) for y in (110,111)}
Z=WZ|EZ|SZ
for f in doc['frames']:
    print('====',f['id'])
    for i,s in enumerate(f['shapes']):
        if not (s.get('road') or '路' in str(s.get('label',''))): continue
        cells=V4.cells_center([s],require_solid=False)
        hit=cells&Z
        if hit:
            print(' idx',i,'type',s['type'],s.get('label'),s.get('rect') or ('pts=%d'%len(s.get('points',[]))),'cells',len(cells),'hit',sorted(hit)[:12],len(hit))
