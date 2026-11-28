# -*- coding: utf-8 -*-
"""删除 v5 的全部 label:"崖" / label:"空房" 形状（五帧，文本级）。

这些形状在每帧 shapes 数组的末尾（连续 9 个），删除从「最后一个非 dress 形状的
结尾」到「最后一个 dress 形状的结尾」这一段文本，保留数组正常闭合。
"""
import json
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, 'data', 'frames.json')
sys.path.insert(0, os.path.join(ROOT, 'lab'))
from _shift_x import array_objects  # noqa: E402

t = open(P, encoding='utf-8').read()
edits = []
for (lb, rb, objs) in array_objects(t, 'shapes'):
    labels = [str(json.loads(t[s:e]).get('label', '')) for (s, e) in objs]
    idx = [i for i, l in enumerate(labels) if l in ('崖', '空房')]
    assert idx, '没有 dress 形状'
    assert idx == list(range(idx[0], len(objs))), 'dress 不在数组末尾: %s' % idx
    keep_end = objs[idx[0] - 1][1]
    last_end = objs[-1][1]
    edits.append((keep_end, last_end, ''))
    print('删除 %d 个 dress 形状（%s）' % (len(idx), labels[idx[0]:idx[0] + 3]))

for s, e, txt in sorted(edits, reverse=True):
    t = t[:s] + txt + t[e:]
d = json.loads(t)
print('shapes/frame', [len(f['shapes']) for f in d['frames']])
print('dress 残留', sum(1 for f in d['frames'] for s in f['shapes'] if s.get('label') in ('崖', '空房')))
with open(P, 'w', encoding='utf-8', newline='') as fh:
    fh.write(t)
print('WROTE', P, 'lines', len(t.split('\n')))