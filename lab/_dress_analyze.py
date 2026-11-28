# -*- coding: utf-8 -*-
"""分析 frames.json 的 shapes：类型/实心/覆盖格，及跨帧差异。"""
import json, collections

P = 'data/frames.json'
d = json.loads(open(P, 'rb').read().decode('utf-8'))
print('world', d['world'], 'safe', d['safe_top'], d['safe_bottom'], 'start', d['start_frame'], d['start_pos'])
TILE = 32
W, H = 150, 112


def shape_tiles(sh):
    """返回该形状覆盖的格集合。"""
    out = set()
    t = sh.get('type')
    if t == 'rect':
        x, y, w, h = sh['rect']
        x0 = int(x // TILE); y0 = int(y // TILE)
        x1 = int((x + w - 1) // TILE); y1 = int((y + h - 1) // TILE)
        for gy in range(y0, y1 + 1):
            for gx in range(x0, x1 + 1):
                # 覆盖率过半才算实心（粗略）
                cw = min(x + w, (gx + 1) * TILE) - max(x, gx * TILE)
                ch = min(y + h, (gy + 1) * TILE) - max(y, gy * TILE)
                if cw * ch * 2 >= TILE * TILE:
                    out.add((gx, gy))
    elif t == 'circle':
        cx, cy, r = sh['circle']
        for gy in range(int((cy - r) // TILE), int((cy + r) // TILE) + 1):
            for gx in range(int((cx - r) // TILE), int((cx + r) // TILE) + 1):
                px = gx * TILE + TILE / 2
                py = gy * TILE + TILE / 2
                if (px - cx) ** 2 + (py - cy) ** 2 <= r * r:
                    out.add((gx, gy))
    elif t == 'polygon':
        pts = sh['points']
        # 扫描线：格中心是否在多边形内
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        for gy in range(int(min(ys) // TILE), int(max(ys) // TILE) + 1):
            for gx in range(int(min(xs) // TILE), int(max(xs) // TILE) + 1):
                px = gx * TILE + TILE / 2
                py = gy * TILE + TILE / 2
                inside = False
                n = len(pts)
                for i in range(n):
                    x1, y1 = pts[i]
                    x2, y2 = pts[(i + 1) % n]
                    if (y1 > py) != (y2 > py):
                        xi = x1 + (py - y1) * (x2 - x1) / (y2 - y1)
                        if px < xi:
                            inside = not inside
                if inside:
                    out.add((gx, gy))
    return out


def load():
    fr = {}
    for f in d['frames']:
        fr[f['id']] = f
    return fr


fr = load()
ids = [f['id'] for f in d['frames']]
for fid in ids:
    f = fr[fid]
    cnt = collections.Counter()
    solid_tiles = set()
    for sh in f['shapes']:
        cnt[(sh.get('type'), bool(sh.get('solid')), sh.get('label'))] += 1
        if sh.get('solid'):
            solid_tiles |= shape_tiles(sh)
    print(fid, 'shapes', len(f['shapes']), 'solid tiles', len(solid_tiles))
    for k, v in sorted(cnt.items(), key=lambda kv: -kv[1]):
        print('   ', k, v)

print()
print('== pairwise solid diff (free_in_A && solid_in_B) ==')
S = {fid: set() for fid in ids}
for fid in ids:
    for sh in fr[fid]['shapes']:
        if sh.get('solid'):
            S[fid] |= shape_tiles(sh)
for a in ids:
    row = []
    for b in ids:
        row.append(len(S[a] - S[b]))
    print(a, row)

print()
print('== a4 - a1 (8 tiles?) ==')
diff = sorted(S['a4_2001'] - S['a1_1926'])
print(len(diff), diff)
print('a1 - a4', sorted(S['a1_1926'] - S['a4_2001']))