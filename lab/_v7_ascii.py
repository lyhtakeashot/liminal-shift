# -*- coding: utf-8 -*-
"""v7 调试：把东街一带打成 ASCII 格图（实心 / 路 / 院墙 / 院门 / 房子墙）。
用法: python lab/_v7_ascii.py [frame_id] [x0 x1 y0 y1]
"""
import json
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'lab'))
import _dress_v4_verify as V4  # noqa: E402

TILE = 32
d = json.load(open(os.path.join(ROOT, 'data', 'frames.json'), encoding='utf-8'))
houses = {h['id']: h for h in json.load(
    open(os.path.join(ROOT, '_ref', 'houses', 'houses_data.json'), encoding='utf-8'))}

fid = sys.argv[1] if len(sys.argv) > 1 else 'a1_1926'
x0, x1 = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 4 else (95, 149)
y0, y1 = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 4 else (30, 60)
fr = [f for f in d['frames'] if f['id'] == fid][0]

blk = set()
road = set()
gate = set()
wall = set()
for s in fr['shapes']:
    lab = str(s.get('label', ''))
    if s.get('road') or lab == '路':
        road |= V4.cells_center([s], require_solid=False)
        continue
    if lab == '院墙':
        wall |= V4.cells_probe([s], houses)
        continue
    if lab == '院门':
        gate |= V4.cells_probe([s], houses)
        continue
    blk |= V4.cells_probe([s], houses)

print('   ' + ''.join(str((x // 10) % 10) for x in range(x0, x1 + 1)))
print('   ' + ''.join(str(x % 10) for x in range(x0, x1 + 1)))
for y in range(y0, y1 + 1):
    row = []
    for x in range(x0, x1 + 1):
        c = (x, y)
        if c in gate:
            ch = 'G'
        elif c in wall:
            ch = 'W'
        elif c in blk:
            ch = '#'
        elif c in road:
            ch = 'r'
        else:
            ch = '.'
        row.append(ch)
    print('%3d %s' % (y, ''.join(row)))
print('houses:', [(s['id'], s['pos']) for s in fr['shapes'] if s.get('type') == 'house'])