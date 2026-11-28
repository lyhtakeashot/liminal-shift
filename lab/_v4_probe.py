# -*- coding: utf-8 -*-
import json, collections
d = json.load(open('data/frames.json', encoding='utf-8'))
f = d['frames'][0]
c = collections.Counter()
for s in f['shapes']:
    c[(s.get('type'), s.get('label', ''), s.get('solid', False))] += 1
for k, v in sorted(c.items(), key=lambda x: -x[1]):
    print(v, k)
print('--- dress/empty samples ---')
for s in f['shapes']:
    if s.get('label') in ('崖', '坡肩', '围栏') or str(s.get('id', '')).startswith('empty'):
        print(json.dumps(s, ensure_ascii=False)[:400])
print('--- frames counts ---')
for fr in d['frames']:
    cc = collections.Counter(s.get('label', '') for s in fr['shapes'])
    print(fr['id'], len(fr['shapes']), dict(cc))
print('--- hotspots a1 ---')
for h in f['hotspots']:
    print(json.dumps(h, ensure_ascii=False)[:200])