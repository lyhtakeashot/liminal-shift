# -*- coding: utf-8 -*-
"""诊断：主路带（y=1632/1664/1696）在改前/改后分别被哪些 x 挡住。"""
import json
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'lab'))
import _dress_verify as DV  # noqa: E402

HOUSES = {h['id']: h for h in json.load(
    open(os.path.join(ROOT, '_ref', 'houses', 'houses_data.json'), encoding='utf-8'))}
XS = list(range(40, 4800, 32))


def blocked_x(frame, y):
    rects = DV.solid_rects_of_frame(frame, HOUSES)
    out = []
    for x in XS:
        hit = False
        for r in rects:
            rx, ry, rw, rh = (float(v) for v in r)
            if (rx - 14 < x < rx + rw + 14) and (ry - 14 < y < ry + rh + 14):
                hit = True
                break
        if hit:
            out.append(x)
    return out


def runs(xs):
    if not xs:
        return []
    out = []
    s = xs[0]
    p = xs[0]
    for x in xs[1:]:
        if x == p + 32:
            p = x
        else:
            out.append((s, p))
            s = p = x
    out.append((s, p))
    return out


for path in ('data/frames.json', 'lab/_v6_bak/frames.pre_v6.json'):
    d = json.load(open(os.path.join(ROOT, path), encoding='utf-8'))
    print('==', path)
    for y in (1632, 1664, 1696):
        for k, f in enumerate(d['frames']):
            b = blocked_x(f, y)
            print('  y=%d %s blocked=%2d runs=%s' % (y, f['id'], len(b), runs(b)))