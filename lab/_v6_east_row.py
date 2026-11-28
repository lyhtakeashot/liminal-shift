# -*- coding: utf-8 -*-
"""v6 任务3（几何部分）：东街三栋空房 reprogram 成连续门面 + 接线。

改动（五帧一致，只动 frames.json）：
  · empty_e2.pos.x 3872 -> 3744，empty_e3.pos.x 4320 -> 4064
    -> 三栋 10x5 格 lot 首尾相接：gx107..116 / 117..126 / 127..136（y40..44）
  · 三个「空房 · 东街」热点跟着门面重定：3584 / 3904 / 4224（各自门面正中，y1456）
  · 不新建房屋、不改 _ref/houses/houses_data.json、不改 id

缝：三栋 lot 相邻，各自的墙在接缝处是相邻两列实心（无空隙），无需补 rect。
东端接线由 _v6_ring.py 的东侧山体在 y40..44 多咬 2 格（137..138）完成。
"""
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, 'data', 'frames.json')
sys.path.insert(0, os.path.join(ROOT, 'lab'))
from _shift_x import array_objects, RE_POS  # noqa: E402

NEWPOS = {'empty_e2': 3744, 'empty_e3': 4064}
HOTX = {'（一）': 3584, '（二）': 3904, '（三）': 4224}

t = open(P, encoding='utf-8').read()
edits = []
for (lb, rb, objs) in array_objects(t, 'shapes'):
    for (s, e) in objs:
        sd = json.loads(t[s:e])
        if sd.get('type') != 'house' or sd.get('id') not in NEWPOS:
            continue
        m = RE_POS.search(t, s, e)
        old = int(m.group(1))
        new = NEWPOS[sd['id']]
        edits.append((m.start(1), m.end(1), str(new)))
        print('house %s pos.x %d -> %d' % (sd['id'], old, new))
for (lb, rb, objs) in array_objects(t, 'hotspots'):
    for (s, e) in objs:
        sd = json.loads(t[s:e])
        title = str(sd.get('title', ''))
        if '空房' not in title:
            continue
        for k, v in HOTX.items():
            if k in title:
                m = RE_POS.search(t, s, e)
                edits.append((m.start(1), m.end(1), str(v)))
                print('hotspot %s pos.x %s -> %d' % (title[:14], m.group(1), v))

for s, e, txt in sorted(edits, reverse=True):
    t = t[:s] + txt + t[e:]
d = json.loads(t)
for f in d['frames']:
    hs = [(x['id'], x['pos']) for x in f['shapes'] if x.get('type') == 'house' and x['id'].startswith('empty_')]
    print(f['id'], hs)
with open(P, 'w', encoding='utf-8', newline='') as fh:
    fh.write(t)
print('WROTE', P, 'edits', len(edits))