# -*- coding: utf-8 -*-
import json, io
TILE = 32
d = json.load(io.open('data/frames.json', encoding='utf-8'))
houses = {str(h['id']): h for h in json.load(io.open('_ref/houses/houses_data.json', encoding='utf-8'))}
out = []
def p(*a): out.append(' '.join(str(x) for x in a))

p('=== house lots (cells) ===')
for hid, h in houses.items():
    lot = h.get('lot', [0,0,0,0])
    wings = h.get('wings', [])
    p(' ', hid, 'lot', lot, 'wings', wings, 'doors', len(h.get('doors', [])), 'rooms', len(h.get('rooms', [])), 'ruin', h.get('ruin', False))

p('=== per-frame house world bbox (cells) ===')
for fr in d['frames']:
    for s in fr['shapes']:
        if s.get('type') == 'house':
            h = houses.get(str(s.get('id')))
            lot = h['lot']; px, py = s['pos']
            p(' ', fr['id'], s['id'], 'gx', px//TILE, (px//TILE)+lot[2], 'gy', py//TILE, (py//TILE)+lot[3])

p('=== field rects a1 (cells) ===')
for fr in d['frames'][:1]:
    tot = 0
    for s in fr['shapes']:
        if s.get('type')=='rect' and (s.get('label') or '')=='' and not s.get('road') and s.get('solid') is False:
            r = s['rect']
            gx0, gy0 = r[0]//TILE, r[1]//TILE
            gx1, gy1 = (r[0]+r[2])//TILE, (r[1]+r[3])//TILE
            tot += (gx1-gx0)*(gy1-gy0)
            p('  ', s['rect'], 'cells gx', gx0, gx1, 'gy', gy0, gy1, 'n', (gx1-gx0)*(gy1-gy0))
    p('  total', tot)

p('=== road cells per frame (min/max) ===')
for fr in d['frames']:
    cells = set()
    for s in fr['shapes']:
        if s.get('road') or s.get('label') == '路':
            if s.get('type') == 'rect':
                r = s['rect']
                for gy in range(r[1]//TILE, (r[1]+r[3]-1)//TILE+1):
                    for gx in range(r[0]//TILE, (r[0]+r[2]-1)//TILE+1):
                        cells.add((gx, gy))
            elif s.get('type') == 'polygon':
                from itertools import product
                pts = s['points']
                xs = [q[0] for q in pts]; ys = [q[1] for q in pts]
                for gy in range(int(min(ys))//TILE, int(max(ys))//TILE+1):
                    for gx in range(int(min(xs))//TILE, int(max(xs))//TILE+1):
                        # simple bbox test of centre inside poly
                        x = gx*TILE+16; y = gy*TILE+16; c=False
                        for i in range(len(pts)):
                            x1,y1 = pts[i]; x2,y2 = pts[(i+1)%len(pts)]
                            if (y1>y) != (y2>y):
                                if x < (x2-x1)*(y-y1)/(y2-y1)+x1: c = not c
                        if c: cells.add((gx,gy))
    xs = [c[0] for c in cells]; ys = [c[1] for c in cells]
    p(' ', fr['id'], 'n', len(cells), 'gx', min(xs), max(xs), 'gy', min(ys), max(ys))
    west = sorted(c for c in cells if c[0] <= 14)
    east = sorted(c for c in cells if c[0] >= 135)
    p('    west cells', west[:24], '...' if len(west)>24 else '')
    p('    east cells', east[:24], '...' if len(east)>24 else '')

io.open('lab/_v4_obstacles.txt','w',encoding='utf-8').write('\n'.join(out))
print('ok', len(out))