# -*- coding: utf-8 -*-
"""把五帧现状画成 150x112 的 ASCII 用地表，便于选点。"""
import sys
sys.path.insert(0, 'lab')
from _dress_verify import *
import json

frames = load_frames(); houses = load_houses()
TILE = 32; GW, GH = 150, 112

def rect_cells(px):
    x, y, w, h = px
    return {(gx, gy) for gy in range(int(y // 32), int((y + h - 1) // 32) + 1)
            for gx in range(int(x // 32), int((x + w - 1) // 32) + 1)}

def field_cells(f):
    out = set()
    for sd in f['shapes']:
        if sd.get('type') == 'rect' and not sd.get('solid', False) and not sd.get('road') and 'label' in sd and sd['label'] == '':
            out |= rect_cells(sd['rect'])
    return out

def road_cells(f):
    out = set()
    for sd in f['shapes']:
        if sd.get('road'):
            out |= rect_cells(sd['rect'])
        elif sd.get('type') == 'polygon' and sd.get('label') in ('路', '岛'):
            # 用 4px 采样近似
            pts = sd['points']
            xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
            for gy in range(int(min(ys)//32), int(max(ys)//32)+1):
                for gx in range(int(min(xs)//32), int(max(xs)//32)+1):
                    px, py = gx*32+16, gy*32+16
                    inside = False; n = len(pts)
                    for i in range(n):
                        x1,y1 = pts[i]; x2,y2 = pts[(i+1)%n]
                        if (y1 > py) != (y2 > py):
                            xi = x1 + (py-y1)*(x2-x1)/(y2-y1)
                            if px < xi: inside = not inside
                    if inside: out.add((gx,gy))
    return out

def house_cells(f):
    out = set()
    for sd in f['shapes']:
        if sd.get('type') == 'house':
            hd = houses[str(sd['id'])]
            lot = hd['lot']; pos = sd['pos']
            x0, y0 = int(pos[0]//32), int(pos[1]//32)
            for gy in range(y0+lot[1], y0+lot[3]+1):
                for gx in range(x0+lot[0], x0+lot[2]+1):
                    out.add((gx, gy))
    return out

fid = sys.argv[1] if len(sys.argv) > 1 else 'a1_1926'
f = [x for x in frames['frames'] if x['id'] == fid][0]
solid = set()
for gy in range(GH):
    for gx in range(GW):
        if not is_free([], 0, 0):
            pass
rects = solid_rects_of_frame(f, houses)
for gy in range(GH):
    for gx in range(GW):
        if not is_free(rects, gx*32+16, gy*32+16):
            solid.add((gx, gy))
road = road_cells(f); field = field_cells(f); hc = house_cells(f)

def cell(gx, gy):
    if (gx, gy) in hc: return 'H'
    if (gx, gy) in solid: return '#'
    if (gx, gy) in road: return '='
    if (gx, gy) in field: return ','
    return '.'

print('==== %s ====  (# solid  H house-lot  = road  , field  . free)' % fid)
for gy in range(GH):
    print('%3d %s' % (gy, ''.join(cell(gx, gy) for gx in range(GW))))
print('    ' + ''.join(str((gx // 10) % 10) for gx in range(GW)))
print('    ' + ''.join(str(gx % 10) for gx in range(GW)))