# -*- coding: utf-8 -*-
"""v7 设计探针：算「五帧同时空闲」的格子图（不含房子 lot2，含热点禁入圈）。

用法: python lab/_v7_free.py [x0 x1 y0 y1] [--lot2]
  . = 五帧都空（既非实心、也非路）
  # = 至少一帧实心/房子
  r = 至少一帧是路
  h = 落在某栋房 lot+2 内（--lot2 打开才显示）
  o = 落在某个 house 热点 ±1 内
"""
import json
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'lab'))
import _dress_v4_verify as V4  # noqa: E402

d = json.load(open(os.path.join(ROOT, 'data', 'frames.json'), encoding='utf-8'))
house_list = json.load(open(os.path.join(ROOT, '_ref', 'houses', 'houses_data.json'),
                           encoding='utf-8'))
houses = {h['id']: h for h in house_list}

args = [a for a in sys.argv[1:] if not a.startswith('--')]
use_lot2 = '--lot2' in sys.argv
x0, x1, y0, y1 = (int(args[0]), int(args[1]), int(args[2]), int(args[3])) if len(args) >= 4 \
    else (55, 140, 30, 52)

solid_all, road_all, solid_any = None, set(), set()
for fr in d['frames']:
    s_i, r_i = set(), set()
    for s in fr['shapes']:
        lab = str(s.get('label', ''))
        if s.get('road') or lab == '路':
            r_i |= V4.cells_center([s], require_solid=False)
        else:
            s_i |= V4.cells_probe([s], houses)
    solid_any |= s_i
    road_all |= r_i
    solid_all = s_i if solid_all is None else (solid_all & s_i)

# lot+2
lot2 = set()
for h in house_list:
    lot = h.get('lot')
    if not lot:
        continue
    lx, ly, lw, lh = lot
    for yy in range(int(ly) - 2, int(ly + lh) + 2):
        for xx in range(int(lx) - 2, int(lx + lw) + 2):
            lot2.add((xx, yy))

# 房子在 frames 里的落格（含 lot 本体）
house_cells = set()
for fr in d['frames']:
    for s in fr['shapes']:
        if s.get('type') == 'house':
            hid = str(s.get('id', ''))
            hh = houses.get(hid)
            if not hh or not hh.get('lot'):
                continue
            px, py = int(s['pos'][0]) // 32, int(s['pos'][1]) // 32
            lx, ly, lw, lh = [int(v) for v in hh['lot']]
            for yy in range(py + ly, py + ly + lh):
                for xx in range(px + lx, px + lx + lw):
                    house_cells.add((xx, yy))

hot = set()
for fr in d['frames']:
    for h in fr.get('hotspots', []):
        hx, hy = int(h['pos'][0]) // 32, int(h['pos'][1]) // 32
        for yy in range(hy - 1, hy + 2):
            for xx in range(hx - 1, hx + 2):
                hot.add((xx, yy))

print('    ' + ''.join(str((x // 10) % 10) for x in range(x0, x1 + 1)))
print('    ' + ''.join(str(x % 10) for x in range(x0, x1 + 1)))
for y in range(y0, y1 + 1):
    row = []
    for x in range(x0, x1 + 1):
        c = (x, y)
        if c in solid_any or c in house_cells:
            ch = '#'
        elif c in road_all:
            ch = 'r'
        elif c in hot:
            ch = 'o'
        elif use_lot2 and c in lot2:
            ch = 'h'
        else:
            ch = '.'
        row.append(ch)
    print('%3d %s' % (y, ''.join(row)))

print('free_in_all5 =', len([c for c in
      {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}
      if c not in solid_any and c not in road_all and c not in house_cells]))