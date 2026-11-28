# -*- coding: utf-8 -*-
import json, sys, collections
sys.stdout.reconfigure(encoding='utf-8')
fr = json.load(open('data/frames.json', encoding='utf-8'))
for f in fr['frames'][:1] + fr['frames'][2:3]:
    print('==', f['id'])
    xs = collections.Counter()
    left = []
    for s in f['shapes']:
        if s.get('type') == 'rect' and s.get('label') == '路':
            x, y, w, h = s['rect']
            xs[(x, y, w, h)] = 1
            if x < 400:
                left.append(s['rect'])
    print('left tiles', sorted(left))
    # main run grouping by y
    byY = collections.Counter()
    for s in f['shapes']:
        if s.get('type') == 'rect' and s.get('label') == '路':
            byY[s['rect'][1]] += 1
    print('count by y', dict(byY))
    print('x range', min(s['rect'][0] for s in f['shapes'] if s.get('type')=='rect' and s.get('label')=='路'), max(s['rect'][0] for s in f['shapes'] if s.get('type')=='rect' and s.get('label')=='路'))