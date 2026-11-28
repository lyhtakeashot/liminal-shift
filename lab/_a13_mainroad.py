# -*- coding: utf-8 -*-
import io, json
d = json.load(io.open('data/frames.json', encoding='utf-8'))
out = []
for fr in d['frames']:
    if fr['id'] not in ('a1_1926', 'a2_1951'):
        continue
    out.append('=' * 70)
    out.append(fr['id'])
    roads = [s['rect'] for s in fr['shapes'] if s.get('label') == '路' and s.get('road')]
    # branches = those with y outside main band 1600..1900
    br = [r for r in roads if r[1] < 1600 or r[1] > 1900]
    main = [r for r in roads if 1600 <= r[1] <= 1900]
    out.append('main band rects %d  y range %d..%d' % (len(main), min(r[1] for r in main), max(r[1] for r in main)))
    byx = {}
    for r in main:
        byx[r[0]] = r[1]
    out.append('main y by x: ' + ' '.join('%d:%d' % (k, byx[k]) for k in sorted(byx)))
    out.append('branch rects %d' % len(br))
    for r in sorted(br, key=lambda r: (r[1], r[0])):
        out.append('  (%d,%d)' % (r[0], r[1]))
io.open('lab/_a13_mainroad.txt', 'w', encoding='utf-8').write('\n'.join(out))
print('ok')