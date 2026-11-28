# -*- coding: utf-8 -*-
"""Cluster current road rects into connected components, print bbox/endpoints per frame."""
import io, json
from collections import deque

d = json.load(io.open('data/frames.json', encoding='utf-8'))
out = []

def p(*a):
    out.append(' '.join(str(x) for x in a))

for fr in d['frames']:
    if fr['id'] not in ('a1_1926', 'a2_1951', 'a3_1976'):
        continue
    p('=' * 80)
    p(fr['id'])
    roads = [s for s in fr['shapes'] if s.get('label') == '路' and s.get('road')]
    p(' road rects', len(roads))
    # build cell set
    cells = {}
    for s in roads:
        x, y, w, h = s['rect']
        cells[(x, y)] = s
    seen = set()
    comps = []
    for c in cells:
        if c in seen:
            continue
        q = deque([c])
        seen.add(c)
        comp = []
        while q:
            cur = q.popleft()
            comp.append(cur)
            cx, cy = cur
            for dx in (-32, 0, 32):
                for dy in (-64, -32, 0, 32, 64):
                    nb = (cx + dx, cy + dy)
                    if nb in cells and nb not in seen:
                        seen.add(nb)
                        q.append(nb)
        comps.append(comp)
    comps.sort(key=len, reverse=True)
    for comp in comps:
        xs = [c[0] for c in comp]
        ys = [c[1] for c in comp]
        p('  comp n=%d x[%d..%d] y[%d..%d]' % (len(comp), min(xs), max(xs), min(ys), max(ys)))
        if len(comp) < 200:
            p('    cells:', sorted(comp))

io.open('lab/_a13_roadcomps.txt', 'w', encoding='utf-8').write('\n'.join(out))
print('done')