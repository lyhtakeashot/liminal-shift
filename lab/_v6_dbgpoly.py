# -*- coding: utf-8 -*-
"""调试：多边形栅格化与意图格差集。"""
import os
import sys
from collections import Counter

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'lab'))
import _v6_ring as R  # noqa: E402
import _dress_v4_verify as V4  # noqa: E402
import _dress_verify as DV  # noqa: E402

text, d, houses, npcs, dumps = R.load()
frames = d['frames']
sc = R.cell_of(d['start_pos'][0], d['start_pos'][1])
per = {}
for f in frames:
    fid = f['id']
    rs = R.road_shapes(f)
    per[fid] = {
        'blocked': R.blocked_of(dumps[fid]),
        'lot2': R.lot2_cells(f, houses),
        'hot': set().union(*[R.spot3(*h['pos']) for h in f['hotspots']]),
        'npc': set().union(*[R.spot3(*n['pos']) for n in npcs if n['frame'] == fid]),
    }
forbid = set()
for v in per.values():
    forbid |= v['blocked'] | v['lot2'] | v['hot'] | v['npc']
forbid.add(sc)
dw, de, ds = R.depths(forbid, 'w'), R.depths(forbid, 'e'), R.depths(forbid, 's')
for y in range(R.CONN_Y0, R.CONN_Y1 + 1):
    de[y] = max(de[y], R.GW - R.CONN_X0)
mountain = R.build_cells(dw, de, ds)
got = set()
for tag, polys in (('w', R.poly_west(dw)), ('e', R.poly_east(de)), ('s', R.poly_south(ds))):
    g = set()
    for p in polys:
        g |= V4._raster(DV.polygon_rects([list(q) for q in R.dedupe(p)]), True)
    print(tag, 'intended-missing', len((set())), 'cells', len(g))
    got |= g
miss = mountain - got
extra = got - mountain
print('MISSING', len(miss))
for (x, y) in sorted(miss)[:60]:
    print(' miss', x, y, 'dw/de/ds', dw[y], de[y], ds[x])
print('EXTRA', len(extra), sorted(extra)[:20])
print('per-row missing count', Counter(y for _x, y in miss).most_common(10))
print('per-col missing count', Counter(x for x, _y in miss).most_common(10))