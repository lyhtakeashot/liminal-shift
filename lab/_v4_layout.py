# -*- coding: utf-8 -*-
import json, io, os
TILE = 32
d = json.load(io.open('data/frames.json', encoding='utf-8'))
f = d['frames'][0]
out = []
def p(*a):
    out.append(' '.join(str(x) for x in a))

p('=== world ===', json.dumps(d.get('world'), ensure_ascii=False))
p('=== start ===', json.dumps({k: d.get(k) for k in ('start_frame','start_pos','safe_top','safe_bottom')}, ensure_ascii=False))

p('=== roads (frame a1) ===')
for s in f['shapes']:
    if s.get('road') or s.get('label') == '路':
        r = s.get('rect') or (s.get('points') and [min(q[0] for q in s['points']), min(q[1] for q in s['points']), max(q[0] for q in s['points'])-min(q[0] for q in s['points']), max(q[1] for q in s['points'])-min(q[1] for q in s['points'])])
        p(' ', s.get('type'), s.get('label',''), s.get('road'), r, 'cells x', (r[0]//TILE, r[1]//TILE, (r[0]+r[2])/TILE, (r[1]+r[3])/TILE))

p('=== river polygons all frames ===')
for fr in d['frames']:
    for s in fr['shapes']:
        if s.get('label') == '河':
            xs=[q[0] for q in s.get('points',[])]; ys=[q[1] for q in s.get('points',[])]
            if not xs:
                r=s.get('rect',[0,0,0,0]); xs=[r[0],r[0]+r[2]]; ys=[r[1],r[1]+r[3]]
            p(' ', fr['id'], s.get('type'), 'px', [min(xs),min(ys),max(xs),max(ys)], 'cells', [min(xs)//TILE,min(ys)//TILE,max(xs)//TILE,max(ys)//TILE])

p('=== field rects (frame a1) ===')
xs=[]; ys=[]
for s in f['shapes']:
    if s.get('type')=='rect' and (s.get('label') or '')=='' and not s.get('road') and s.get('solid') is False:
        r=s['rect']; xs += [r[0], r[0]+r[2]]; ys += [r[1], r[1]+r[3]]
p('  field union px', [min(xs),min(ys),max(xs),max(ys)], 'cells', [min(xs)//TILE,min(ys)//TILE,max(xs)//TILE-1,max(ys)//TILE-1], 'n', sum(1 for s in f['shapes'] if s.get('type')=='rect' and (s.get('label') or '')=='' and not s.get('road') and s.get('solid') is False))

p('=== npc ===')
npc = json.load(io.open('data/npc.json', encoding='utf-8'))
p('  type', type(npc).__name__, 'len', len(npc))
def walk(o, path=''):
    if isinstance(o, dict):
        if 'pos' in o:
            pos=o['pos']; p('  ', path, o.get('id') or o.get('name'), pos, 'cells', (pos[0]//TILE, pos[1]//TILE))
        for k,v in o.items():
            walk(v, path+'/'+str(k))
    elif isinstance(o, list):
        for i,v in enumerate(o):
            walk(v, path+'[%d]'%i)
walk(npc)

p('=== house shapes per frame ===')
for fr in d['frames']:
    p(' frame', fr['id'])
    for s in fr['shapes']:
        if s.get('type')=='house':
            p('   ', s.get('id'), s.get('pos'), s.get('solid'), s.get('label',''))

p('=== hotspots extents per frame ===')
for fr in d['frames']:
    pts=[h['pos'] for h in fr.get('hotspots',[])]
    if pts:
        p(' ', fr['id'], 'n', len(pts), 'gx', min(q[0] for q in pts)//TILE, max(q[0] for q in pts)//TILE, 'gy', min(q[1] for q in pts)//TILE, max(q[1] for q in pts)//TILE)

io.open('lab/_v4_layout.txt','w',encoding='utf-8').write('\n'.join(out))
print('wrote', len(out), 'lines')