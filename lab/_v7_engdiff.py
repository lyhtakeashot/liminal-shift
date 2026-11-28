# -*- coding: utf-8 -*-
"""ENGINE_REST 差集定位：frames.json 复算的 rest 格 vs 引擎导出 solid_rects 格，
把对称差按 y 压成区间打出来。用法：python lab/_v7_engdiff.py [fid]"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
sys.stdout.reconfigure(encoding='utf-8')

import _dress_v4_verify as V4  # noqa: E402

frames = json.load(open('data/frames.json', encoding='utf-8'))['frames']
houses = {h['id']: h for h in json.load(
    open('_ref/houses/houses_data.json', encoding='utf-8'))}
fid = sys.argv[1] if len(sys.argv) > 1 else 'a1_1926'
fr = [f for f in frames if f['id'] == fid][0]

rest = [s for s in fr['shapes'] if s.get('label') != '崖']
calc = set()
for sd in rest:
    if sd.get('solid') is True:
        calc |= V4.cells_probe([sd], houses)

sd = json.load(open('lab/_solids_%s.json' % fid, encoding='utf-8'))
eng = V4._raster([tuple(r) for r in sd['solid_rects']], True)

print(fid, 'calc', len(calc), 'eng', len(eng),
      'only_calc', len(calc - eng), 'only_eng', len(eng - calc))


def show(name, cells):
    rows = {}
    for x, y in cells:
        rows.setdefault(y, []).append(x)
    for y in sorted(rows):
        xs = sorted(rows[y])
        segs = []
        s = p = xs[0]
        for x in xs[1:]:
            if x != p + 1:
                segs.append((s, p))
                s = x
            p = x
        segs.append((s, p))
        print('  %-9s y=%2d  %s' % (name, y, ' '.join(
            '%d..%d' % (a, b) if a != b else str(a) for a, b in segs)))


show('ONLY_CALC', calc - eng)
show('ONLY_ENG', eng - calc)