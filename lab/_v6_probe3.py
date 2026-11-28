# -*- coding: utf-8 -*-
import json, sys
sys.stdout.reconfigure(encoding='utf-8')
d = json.load(open('data/frames.json', encoding='utf-8'))

for fid in ('a4_2001', 'a5_2026', 'a1_1926'):
    f = next(x for x in d['frames'] if x['id'] == fid)
    print('\n=====', fid)
    for i, s in enumerate(f['shapes']):
        t = s.get('type')
        if t == 'house':
            print(i, 'house', s.get('id'), s.get('pos'), {k: v for k, v in s.items() if k not in ('type', 'id', 'pos')})
        elif t == 'polygon':
            pts = s['points']
            print(i, 'polygon', repr(s.get('label')), s.get('note'), 'solid=%s' % s.get('solid'), 'n=%d' % len(pts),
                  'x[%s..%s] y[%s..%s]' % (min(p[0] for p in pts), max(p[0] for p in pts), min(p[1] for p in pts), max(p[1] for p in pts)))
        elif t == 'rect':
            print(i, 'rect', repr(s.get('label')), s.get('note'), 'rect=', s.get('rect'), 'solid=%s' % s.get('solid'), 'road=%s' % s.get('road'), 'color=%s' % s.get('color'))
        else:
            print(i, t, {k: v for k, v in s.items() if k != 'points'})