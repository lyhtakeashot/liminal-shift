# -*- coding: utf-8 -*-
"""greybox_check._scan_reach 口径下 v4 -> v5 的 standable 变化分解。

walk 采样点与 _mdtest/greybox_check.gd:300 完全一致：
    for y in range(240, 3600, 32): for x in range(40, 4800, 32)
判定用 frame_data.gd 的 is_free：28x28 probe(CHAR_RADIUS=14) 与 solid_rects 相交。
standable = 五帧都 free；to_a5 = 五帧都 free（同一口径，greybox 里两者定义相同）。
"""
import json
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _dress_verify as DV  # noqa: E402

TILE, GW, GH = 32, 150, 112
START = (64, 58)


def load(path):
    doc = json.load(open(path, encoding='utf-8'))
    return doc


def frame_rects(doc, houses):
    out = {}
    for f in doc['frames']:
        out[f['id']] = DV.solid_rects_of_frame(f, houses)
    return out


def main():
    v4 = load('lab/_frames_v4_backup.json')
    v5 = load('data/frames.json')
    houses = DV.load_houses()
    r4 = frame_rects(v4, houses)
    r5 = frame_rects(v5, houses)
    ids = [f['id'] for f in v5['frames']]
    pts = [(x, y) for y in range(240, 3600, 32) for x in range(40, 4800, 32)]
    free4 = {i: [DV.is_free(r4[i], x, y) for (x, y) in pts] for i in ids}
    free5 = {i: [DV.is_free(r5[i], x, y) for (x, y) in pts] for i in ids}
    st4 = sum(1 for k, _ in enumerate(pts) if all(free4[i][k] for i in ids))
    st5 = sum(1 for k, _ in enumerate(pts) if all(free5[i][k] for i in ids))
    freed = [pts[k] for k, _ in enumerate(pts)
             if all(free5[i][k] for i in ids) and not all(free4[i][k] for i in ids)]
    blocked = [pts[k] for k, _ in enumerate(pts)
               if all(free4[i][k] for i in ids) and not all(free5[i][k] for i in ids)]
    print('POINTS=%d' % len(pts))
    print('STANDABLE_V4=%d  STANDABLE_V5=%d  DELTA=%+d' % (st4, st5, st5 - st4))
    print('FREED_BY_V5=%d  NEWLY_BLOCKED_BY_V5=%d  NET=%+d'
          % (len(freed), len(blocked), len(freed) - len(blocked)))
    print('FREED_BY_V5_START_REACHABLE=%d  NEWLY_BLOCKED_START_REACHABLE=%d'
          % (len(reach(free4, ids, pts, freed)), len(reach(free4, ids, pts, blocked))))
    g = {}
    for (x, y) in freed:
        g.setdefault(x // 32, set()).add(y // 32)
    print('FREED 按列(格 gx):', {k: len(v) for k, v in sorted(g.items())})
    g2 = {}
    for (x, y) in blocked:
        g2.setdefault(x // 32, set()).add(y // 32)
    print('BLOCKED 按列(格 gx):', {k: len(v) for k, v in sorted(g2.items())})
    print('TO_A5_V4=%d  TO_A5_V5=%d' % (st4, st5))


def reach(free, ids, pts, subset):
    """subset 里的点在 v4 口径下是否落在 start 的可达连通区（步行 4 邻域）。"""
    ok = {}
    for k, (x, y) in enumerate(pts):
        if all(free[i][k] for i in ids):
            ok[(x // 32, y // 32)] = True
    seen = {START}
    stack = [START]
    while stack:
        gx, gy = stack.pop()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            c = (gx + dx, gy + dy)
            if c in ok and c not in seen:
                seen.add(c)
                stack.append(c)
    out = set()
    for (x, y) in subset:
        # 采样点 x=40+32k 落在格 gx=(x-40)/32+1；用最近的 4 个格任一可达即算可达
        gx0 = (x - 40) // 32 + 1
        gy0 = y // 32
        cands = [(gx0, gy0), (gx0 - 1, gy0), (gx0, gy0 - 1), (gx0 - 1, gy0 - 1)]
        if any(c in seen for c in cands):
            out.add((x, y))
    return out


if __name__ == '__main__':
    main()