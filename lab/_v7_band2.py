# -*- coding: utf-8 -*-
"""把引擎导出的 solid_rects 与 frames.json 里同一条带的 rect 并排列出来。"""
import json
import sys

sys.stdout.reconfigure(encoding='utf-8')
fid = sys.argv[1] if len(sys.argv) > 1 else 'a1_1926'
sd = json.load(open('lab/_solids_%s.json' % fid, encoding='utf-8'))
print('--- ENGINE solid_rects in band x3300..4400 y1200..1500')
for r in sd['solid_rects']:
    x0, y0, w, h = r
    if x0 + w > 3300 and x0 < 4400 and y0 + h > 1200 and y0 < 1500:
        print('  ENG  x%4d y%4d w%4d h%4d   cells x%3d..%3d y%3d..%3d' % (
            x0, y0, w, h, x0 // 32, (x0 + w - 1) // 32, y0 // 32, (y0 + h - 1) // 32))
fr = [f for f in json.load(open('data/frames.json', encoding='utf-8'))['frames']
      if f['id'] == fid][0]
print('--- JSON rect shapes in same band')
for s in fr['shapes']:
    if s.get('type') != 'rect':
        continue
    r = s['rect']
    x0, y0, w, h = r
    if x0 + w > 3300 and x0 < 4400 and y0 + h > 1200 and y0 < 1500:
        print('  JSON x%4d y%4d w%4d h%4d  %-6s solid=%s cells x%3d..%3d y%3d..%3d' % (
            x0, y0, w, h, s.get('label') or '-', s.get('solid'),
            x0 // 32, (x0 + w - 1) // 32, y0 // 32, (y0 + h - 1) // 32))