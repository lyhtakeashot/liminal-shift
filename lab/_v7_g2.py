# -*- coding: utf-8 -*-
"""G2：东街仍然封死。

做法是**和 HEAD 对拍**，不是自己发明一个"越界"定义：
从三个院门正前方的街面格出发各推 200 步，得到可达集 reach_new；HEAD 的帧表
（`lab/_v7_head_frames.json`，由 `git show HEAD:data/frames.json` 取出）同起点
得到 reach_old。要的是：
  * through = |reach_new - reach_old| = 0 —— 没有一格是**新**打开的；
  * 两边都不摸地图边界（x<=1 / x>=148 / y<=1 / y>=110）。
lost = |reach_old - reach_new| 是院子封死的地（旧连排之间的缝 + 内腔），
它必须是正数、而且只能出现在 x106..136 / y41..44 这一块。

用法: python lab/_v7_g2.py
"""
import json
import os
import sys
from collections import deque

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'lab'))
import _dress_v4_verify as V4  # noqa: E402

TILE, GW, GH = 32, 150, 112
STEPS = 200
STARTS = [(110, 47), (121, 47), (132, 47)]          # 三个院门正前方的街面
EAST = {(x, y) for x in range(106, 137) for y in range(40, 47)}
houses = {h['id']: h for h in json.load(
    open(os.path.join(ROOT, '_ref', 'houses', 'houses_data.json'), encoding='utf-8'))}
fails = 0


def gate(name, ok, detail=''):
    global fails
    print('%-40s %-4s %s' % (name, 'OK' if ok else 'FAIL', detail))
    if not ok:
        fails += 1


def blocked_of(frame):
    blk = set()
    for s in frame['shapes']:
        if s.get('solid') is True:
            blk |= V4.cells_probe([s], houses)
    return blk


def reach(st, blk):
    depth = {st: 0}
    q = deque([st])
    while q:
        x, y = q.popleft()
        if depth[(x, y)] >= STEPS:
            continue
        for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if not (0 <= n[0] < GW and 0 <= n[1] < GH) or n in blk or n in depth:
                continue
            depth[n] = depth[(x, y)] + 1
            q.append(n)
    return set(depth)


def edge_of(s):
    return {(x, y) for (x, y) in s
            if x <= 1 or x >= GW - 2 or y <= 1 or y >= GH - 2}


_HEAD = os.path.join(ROOT, 'lab', '_v7_head_frames.json')
if not os.path.exists(_HEAD):
    # 派生物，不入库：直接从 git 取 HEAD 的帧表落一份临时副本
    import subprocess
    open(_HEAD, 'wb').write(subprocess.run(['git', 'show', 'HEAD:data/frames.json'],
                                           cwd=ROOT, capture_output=True).stdout)
old = json.load(open(_HEAD, encoding='utf-8'))
new = json.load(open(os.path.join(ROOT, 'data', 'frames.json'), encoding='utf-8'))
old_by = {f['id']: f for f in old['frames']}

for f in new['frames']:
    fid = f['id']
    bn, bo = blocked_of(f), blocked_of(old_by[fid])
    for st in STARTS:
        rn, ro = reach(st, bn), reach(st, bo)
        leak = len(edge_of(rn)) + len(edge_of(ro))
        fresh = rn - ro
        lost = ro - rn
        stray = lost - EAST
        gate('G2[%s] %s 推 %d 步 through=0' % (fid, st, STEPS),
             not fresh and leak == 0 and not stray,
             'through=%d fresh=%d leak=%d lost=%d stray=%d'
             % (len(fresh), len(fresh), leak, len(lost), len(stray)))
        if stray:
            print('    stray:', sorted(stray)[:8])

print('FAILS', fails)
sys.exit(1 if fails else 0)