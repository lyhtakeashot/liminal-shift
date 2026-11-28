# -*- coding: utf-8 -*-
import json, sys, collections
sys.stdout.reconfigure(encoding='utf-8')
fr = json.load(open('data/frames.json', encoding='utf-8'))
for f in fr['frames']:
    houses = [(s['id'], s['pos']) for s in f['shapes'] if s.get('type') == 'house']
    c = collections.Counter()
    for s in f['shapes']:
        if s.get('type') == 'house':
            c['house'] += 1
        else:
            c[s.get('label', '')] += 1
    print('==', f['id'], 'shapes', len(f['shapes']))
    print('   labels', dict(c))
    print('   houses', houses)
    print('   hotspot ids', [h.get('id') for h in f.get('hotspots', [])])
    print('   hearsay', [(h.get('id'), h.get('at')) for h in f.get('hearsay', [])])