# -*- coding: utf-8 -*-
"""对 HEAD(v5) 的 frames.json 跑一次可达性，确认热点不可达是否为既有问题。"""
import io
import json
import os
import subprocess
import sys
from collections import deque

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'lab'))
import _dress_v4_verify as V4  # noqa: E402

TILE, GW, GH = 32, 150, 112
raw = subprocess.run(['git', 'show', 'HEAD:data/frames.json'], cwd=ROOT,
                     capture_output=True).stdout.decode('utf-8')
d = json.loads(raw)
houses = V4.DV.load_houses()
sc = (int(d['start_pos'][0] // TILE), int(d['start_pos'][1] // TILE))
print('v5 start_pos', d['start_pos'], '-> cell', sc)
edge = {(x, y) for y in range(GH) for x in range(GW)
        if x <= 1 or x >= GW - 2 or y <= 1 or y >= GH - 2}
for f in d['frames']:
    blk = V4.cells_probe(f['shapes'], houses)
    seen, q = {sc}, deque([sc])
    while q:
        x, y = q.popleft()
        for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= n[0] < GW and 0 <= n[1] < GH and n not in seen and n not in blk:
                seen.add(n)
                q.append(n)
    print('%-8s blocked=%d reach=%d leaks=%d standable=%.1f%%' % (
        f['id'], len(blk), len(seen), len(seen & edge),
        100.0 * (GW * GH - len(blk)) / (GW * GH)))
    for h in f['hotspots']:
        c = (int(h['pos'][0] // TILE), int(h['pos'][1] // TILE))
        if c in blk or c not in seen:
            print('   HOT unreach', h.get('title', '')[:10], h['pos'],
                  'blocked' if c in blk else 'isolated')