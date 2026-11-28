# -*- coding: utf-8 -*-
import json, sys
sys.stdout.reconfigure(encoding='utf-8')
d = json.load(open('data/frames.json', encoding='utf-8'))
f = next(x for x in d['frames'] if x['id'] == 'a1_1926')
roads = [s for s in f['shapes'] if s.get('road')]
print('total roads', len(roads))
# group by y
from collections import Counter
print(Counter(s['rect'][1] for s in roads))
for s in roads:
    x, y, w, h = s['rect']
    if y not in (1472, 1504) or x > 4600 or x < 200:
        print('  ', x, y, w, h)
print('--- non-road rects')
for s in f['shapes']:
    if s.get('type') == 'rect' and not s.get('road'):
        print('  ', s.get('label'), s.get('note'), s.get('rect'), s.get('solid'), s.get('color'))