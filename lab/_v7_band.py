# -*- coding: utf-8 -*-
"""v7 设计探针 2：逐帧打印东街横带（x 区间）每行的「实心 / 路面 / 空」占用，
并给出五帧交集掩码，用来定院墙能落在哪几行。

用法: python lab/_v7_band.py [x0] [x1] [y0] [y1]
"""
import json
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'lab'))
import _dress_v4_verify as V4  # noqa: E402

d = json.load(open(os.path.join(ROOT, 'data', 'frames.json'), encoding='utf-8'))
houses = {h['id']: h for h in json.load(
    open(os.path.join(ROOT, '_ref', 'houses', 'houses_data.json'), encoding='utf-8'))}

args = [int(a) for a in sys.argv[1:5]]
x0, x1 = (args[0], args[1]) if len(args) >= 2 else (95, 136)
y0, y1 = (args[2], args[3]) if len(args) >= 4 else (34, 52)

per = {}
for fr in d['frames']:
    s, r = set(), set()
    for sh in fr['shapes']:
        lab = str(sh.get('label', ''))
        if sh.get('road') or lab == '路':
            r |= V4.cells_center([sh], require_solid=False)
        else:
            s |= V4.cells_probe([sh], houses)
    per[fr['id']] = (s, r)

ids = [f['id'] for f in d['frames']]
print('frames:', ids)
print('     ' + ''.join(str((x // 10) % 10) for x in range(x0, x1 + 1)))
print('     ' + ''.join(str(x % 10) for x in range(x0, x1 + 1)))
for y in range(y0, y1 + 1):
    inter = []
    for x in range(x0, x1 + 1):
        ok = True
        for fid, (s, r) in per.items():
            if (x, y) in s or (x, y) in r:
                ok = False
                break
        inter.append('.' if ok else ('r' if any((x, y) in p[1] for p in per.values())
                                     else '#'))
    free_runs = []
    run = None
    for i, ch in enumerate(inter):
        x = x0 + i
        if ch == '.':
            run = (x, x) if run is None else (run[0], x)
        else:
            if run:
                free_runs.append(run)
            run = None
    if run:
        free_runs.append(run)
    print('%3d  %s   free: %s' % (y, ''.join(inter),
          ' '.join('%d-%d(%d)' % (a, b, b - a + 1) for a, b in free_runs)))

print()
print('每帧各行占用（# 实心，r 路，. 空）:')
for fid in ids:
    s, r = per[fid]
    print(' --', fid)
    for y in range(y0, y1 + 1):
        row = ''.join('#' if (x, y) in s else ('r' if (x, y) in r else '.')
                      for x in range(x0, x1 + 1))
        print('   %3d %s' % (y, row))