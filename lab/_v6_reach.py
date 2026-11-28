# -*- coding: utf-8 -*-
"""复刻 _mdtest/greybox_check.gd 的 _scan_reach 口径，在 Python 里算
standable / to_a5 / blocked_at_step / band_* —— 这样就可以拿改前的 frames.json
（lab/_v6_bak/frames.pre_v6.json）和改后的直接对比，不必回退工作区跑两遍 Godot。

口径（与 GDScript 逐条对齐）：
  - 扫描点 x = 40, 72, ..., <4800；y = 240, 272, ..., <3600；
  - 某点「可站」= 该帧 is_free(p)：以 p 为中心 28x28 的方块不与任何 solid_rect 相交
    （scripts/frame_data.gd is_free + CHAR_RADIUS=14）；
  - solid_rects 由 _dress_v4_verify.solid_rects_of_frame 算（含 house 墙体展开、polygon 16px 扫描线）；
  - standable = A1 可站的点数；to_a5 = 在其中推得到 A5（五帧都可站）的点数；
  - blocked_at_step[k] = 在第 k+1 帧第一次被顶住的点数；band = |y-1664| <= 40。

用法: python lab/_v6_reach.py [frames.json ...]
"""
import json
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'lab'))
import _dress_v4_verify as V4  # noqa: E402
import _dress_verify as DV  # noqa: E402  （solid_rects_of_frame 在这里）

HOUSES = {h['id']: h for h in json.load(
    open(os.path.join(ROOT, '_ref', 'houses', 'houses_data.json'), encoding='utf-8'))}

XS = list(range(40, 4800, 32))
YS = list(range(240, 3600, 32))
ROAD_Y = 1664
HALF = 14.0
BAND = 40


def blocked_grid(frame):
    """returns list of bytearray rows (index by y-index), 1 = 被 solid 挡住。"""
    rows = [bytearray(len(XS)) for _ in YS]
    rects = DV.solid_rects_of_frame(frame, HOUSES)
    for r in rects:
        rx, ry, rw, rh = (float(v) for v in r)
        if rw <= 0 or rh <= 0:
            continue
        # p 的 28x28 方块与 rect 相交 <=> lo_x < p.x < hi_x 且 lo_y < p.y < hi_y
        lo_x = rx - HALF      # p.x 必须 > lo_x
        hi_x = rx + rw + HALF  # p.x 必须 < hi_x
        lo_y = ry - HALF
        hi_y = ry + rh + HALF
        i0 = max(0, int((lo_x - XS[0]) // 32) - 1)
        i1 = min(len(XS) - 1, int((hi_x - XS[0]) // 32) + 1)
        j0 = max(0, int((lo_y - YS[0]) // 32) - 1)
        j1 = min(len(YS) - 1, int((hi_y - YS[0]) // 32) + 1)
        for j in range(j0, j1 + 1):
            y = YS[j]
            if not (lo_y < y < hi_y):
                continue
            row = rows[j]
            for i in range(i0, i1 + 1):
                x = XS[i]
                if lo_x < x < hi_x:
                    row[i] = 1
    return rows


def scan(path):
    d = json.load(open(path, encoding='utf-8'))
    frames = d['frames']
    grids = [blocked_grid(f) for f in frames]
    standable = 0
    full = 0
    per_step = [0, 0, 0, 0]
    band_total = 0
    band_full = 0
    for j, y in enumerate(YS):
        g0 = grids[0][j]
        for i, x in enumerate(XS):
            if g0[i]:
                continue
            standable += 1
            ok = True
            for k in range(1, len(grids)):
                if grids[k][j][i]:
                    per_step[k - 1] += 1
                    ok = False
                    break
            if ok:
                full += 1
            if abs(y - ROAD_Y) <= BAND:
                band_total += 1
                if ok:
                    band_full += 1
    return {
        'standable': standable, 'to_a5': full, 'blocked_at_step': per_step,
        'band_total': band_total, 'band_full': band_full,
        'band_ratio': 100.0 * band_full / max(1, band_total),
        'ratio': 100.0 * full / max(1, standable),
    }


def main():
    paths = sys.argv[1:] or [os.path.join(ROOT, 'data', 'frames.json')]
    for p in paths:
        r = scan(p)
        print('== %s' % os.path.relpath(p, ROOT))
        print('  standable=%d  to_a5=%d  ratio=%.0f%%'
              % (r['standable'], r['to_a5'], r['ratio']))
        print('  blocked_at_step=%s  band_total=%d  band_full=%d  band_ratio=%.0f%%'
              % (r['blocked_at_step'], r['band_total'], r['band_full'], r['band_ratio']))


if __name__ == '__main__':
    main()