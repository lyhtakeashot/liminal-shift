# -*- coding: utf-8 -*-
import json, sys
sys.stdout.reconfigure(encoding='utf-8')
d = json.load(open('data/frames.json', encoding='utf-8'))
f = next(x for x in d['frames'] if x['id'] == 'a1_1926')
for s in f['shapes']:
    if s.get('label') == '河':
        print('RIVER', s['points'])
        break
# check all frames river identical
pts = [tuple(map(tuple, x['points'])) for x in d['frames'] for s in x['shapes'] if s.get('label') == '河']
print('river identical across frames:', all(p == pts[0] for p in pts), len(pts))
# road polygons in a4
for fid in ('a4_2001', 'a5_2026'):
    f = next(x for x in d['frames'] if x['id'] == fid)
    print('\n', fid)
    for s in f['shapes']:
        if s.get('type') == 'polygon' and s.get('label') != '河' and s.get('label') != '崖':
            print(s.get('label'), s.get('solid'), s['points'])