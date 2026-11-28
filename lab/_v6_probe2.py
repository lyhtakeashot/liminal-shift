# -*- coding: utf-8 -*-
import json, sys
sys.stdout.reconfigure(encoding='utf-8')
d = json.load(open('data/frames.json', encoding='utf-8'))

def brief(s):
    out = dict(s)
    if 'points' in out and len(out['points']) > 6:
        out['points'] = out['points'][:3] + ['...%d' % len(s['points'])]
    return out

for f in d['frames']:
    print('\n====', f['id'])
    for i, s in enumerate(f['shapes']):
        t = s.get('type'); lab = s.get('label')
        if t == 'house':
            print(i, 'HOUSE', brief(s))
        elif t in ('polygon', 'circle'):
            print(i, t.upper(), brief(s))
        elif lab in ('河', '坝', '岛', '路标') or (lab and '路' in str(lab)):
            print(i, t, brief(s))
    # roads count & sample
    roads = [(i, s) for i, s in enumerate(f['shapes']) if s.get('road') or '路' in str(s.get('label', ''))]
    print('road-ish count', len(roads))
    for i, s in roads[:6]:
        print('  road', i, brief(s))
    print('last 3 roads', [brief(s) for _, s in roads[-3:]])