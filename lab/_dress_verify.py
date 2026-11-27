# -*- coding: utf-8 -*-
"""D1 零卡墙门禁：把五帧的全部实心形状栅格化成 150x112 格，任意两帧
「A 帧可站 / B 帧实心」的格数必须是 0。

判据与引擎严格一致（scripts/frame_data.gd）：
  - 采样点 = 格中心 ((gx+0.5)*32, (gy+0.5)*32)
  - 可站判定 = is_free()：28x28 的 probe（角色半径 14）不与任何 solid_rects 相交
  - solid_rects 的构造逐条照抄：
      rect   -> Rect2(x,y,w,h)
      circle -> 外接 AABB（frame_data.gd:68）
      polygon-> 16px 水平扫描线切成矩形（frame_data.gd:_polygon_scanlines）
      house  -> 墙格 '#'（scripts/house_shape.gd:solid_rects），门洞/院门/lot 边界不挡

只读。输出 MISMATCH=<n>（全部有向帧对的合计）与逐对的明细。
"""
import json
import os
import sys

TILE = 32
GW, GH = 150, 112
CHAR_RADIUS = 14.0
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

FRAMES_PATH = os.path.join(ROOT, 'data', 'frames.json')
HOUSES_PATH = os.path.join(ROOT, '_ref', 'houses', 'houses_data.json')


def load_frames(path=FRAMES_PATH):
    return json.loads(open(path, 'rb').read().decode('utf-8'))


def load_houses(path=HOUSES_PATH):
    arr = json.loads(open(path, 'rb').read().decode('utf-8'))
    return {str(h.get('id', '')): h for h in arr}


# ---------------------------------------------------------------- house grid
def house_wall_cells(hdata, pos):
    """抄 scripts/house_shape.gd 的 grid_of()+solid_rects()：返回绝对格坐标集合。"""
    lot = hdata.get('lot', [0, 0, 0, 0])
    x0, y0, x1, y1 = int(lot[0]), int(lot[1]), int(lot[2]), int(lot[3])
    interior = set()
    for w in hdata.get('wings', []):
        wx, wy, ww, wh = int(w[0]), int(w[1]), int(w[2]), int(w[3])
        for j in range(wy + 1, wy + wh - 1):
            for i in range(wx + 1, wx + ww - 1):
                interior.add((i, j))

    def is_wall(i, j):
        if (i, j) in interior:
            return False
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (i + dx, j + dy) in interior:
                return True
        return False

    part = set()
    for p in hdata.get('partitions', []):
        px1, py1, px2, py2 = int(p[0]), int(p[1]), int(p[2]), int(p[3])
        if px1 == px2:
            for j in range(min(py1, py2), max(py1, py2) + 1):
                part.add((px1, j))
        else:
            for i in range(min(px1, px2), max(px1, px2) + 1):
                part.add((i, py1))

    doors = {(int(d[0]), int(d[1])) for d in hdata.get('doors', [])}
    gates = {(int(g[0]), int(g[1])) for g in hdata.get('gate', [])}

    out = set()
    for j in range(y0, y1 + 1):
        for i in range(x0, x1 + 1):
            if (i, j) in gates or (i, j) in doors:
                continue
            if (i, j) in part or is_wall(i, j):
                out.add((i, j))
    # 房子在 frames.json 里的 pos 是 lot 左上角的世界像素坐标
    return {(gx + int(pos[0]) // TILE, gy + int(pos[1]) // TILE) for gx, gy in out}


# ---------------------------------------------------------------- solids
def polygon_rects(pts):
    """frame_data.gd:_polygon_scanlines 的逐行复刻（16px 一条）。"""
    ys = [float(p[1]) for p in pts]
    min_y, max_y = min(ys), max(ys)
    out = []
    step = 16.0
    y = (min_y // step) * step
    while y < max_y:
        xs = []
        n = len(pts)
        for i in range(n):
            ax, ay = float(pts[i][0]), float(pts[i][1])
            bx, by = float(pts[(i + 1) % n][0]), float(pts[(i + 1) % n][1])
            if (ay <= y < by) or (by <= y < ay):
                t = (y - ay) / (by - ay)
                xs.append(ax + (bx - ax) * t)
        if len(xs) >= 2:
            xs.sort()
            i2 = 0
            while i2 + 1 < len(xs):
                xa, xb = xs[i2], xs[i2 + 1]
                if xb > xa:
                    out.append((xa, y, xb - xa, step))
                i2 += 2
        y += step
    return out


def solid_rects_of_frame(frame, houses):
    """一帧的 solid_rects（世界像素 Rect2 元组），口径 = frame_data.gd:35-75。"""
    out = []
    for sd in frame.get('shapes', []):
        stype = str(sd.get('type', ''))
        is_solid = bool(sd.get('solid', False))
        if stype == 'house':
            if not is_solid:
                continue
            hid = str(sd.get('id', ''))
            hdata = houses.get(hid)
            if not hdata:
                print('WARN house 数据缺失:', hid, file=sys.stderr)
                continue
            pos = sd.get('pos', [0, 0])
            for gx, gy in house_wall_cells(hdata, pos):
                out.append((gx * TILE, gy * TILE, TILE, TILE))
            continue
        if not is_solid:
            continue
        if stype == 'rect':
            r = sd.get('rect', [0, 0, 0, 0])
            out.append((float(r[0]), float(r[1]), float(r[2]), float(r[3])))
        elif stype == 'circle':
            c = sd.get('center', [0, 0])
            rr = float(sd.get('radius', 0))
            out.append((float(c[0]) - rr, float(c[1]) - rr, rr * 2.0, rr * 2.0))
        elif stype == 'polygon':
            pts = sd.get('points', [])
            if len(pts) >= 3:
                out.extend(polygon_rects(pts))
    return out


def is_free(rects, px, py):
    """frame_data.gd:is_free —— 28x28 probe 与任一 Rect2 相交即不可站。"""
    ax0, ay0 = px - CHAR_RADIUS, py - CHAR_RADIUS
    ax1, ay1 = px + CHAR_RADIUS, py + CHAR_RADIUS
    for rx, ry, rw, rh in rects:
        if ax0 < rx + rw and rx < ax1 and ay0 < ry + rh and ry < ay1:
            return False
    return True


def frame_freemap(rects):
    """150x112 的布尔表：格中心可站 = True。"""
    grid = []
    for gy in range(GH):
        row = []
        py = gy * TILE + TILE / 2.0
        for gx in range(GW):
            px = gx * TILE + TILE / 2.0
            row.append(is_free(rects, px, py))
        grid.append(row)
    return grid


def subset(doc, pred):
    """只留 pred 为真的 shapes（用于分层报告：全部 / 不含房 / 只含本次新装饰）。"""
    out = {'frames': []}
    for f in doc['frames']:
        g = dict(f)
        g['shapes'] = [s for s in f.get('shapes', []) if pred(s)]
        out['frames'].append(g)
    return out


def mismatch_cells(maps, a, b):
    out = []
    for gy in range(GH):
        ra, rb = maps[a][gy], maps[b][gy]
        for gx in range(GW):
            if ra[gx] and not rb[gx]:
                out.append((gx, gy))
    return out


def is_dress_shape(s):
    """本次 dress v1 新增的装饰：山/山脊/围栏带 note；空房 id 以 empty_ 开头。"""
    if 'note' in s:
        return True
    return str(s.get('type', '')) == 'house' and str(s.get('id', '')).startswith('empty_')


def analyse(frames=None, houses=None, pred=None):
    frames = frames or load_frames()
    houses = houses or load_houses()
    if pred is not None:
        frames = subset(frames, pred)
    ids = [f['id'] for f in frames['frames']]
    maps = {}
    for f in frames['frames']:
        maps[f['id']] = frame_freemap(solid_rects_of_frame(f, houses))
    pairs = []
    total = 0
    for a in ids:
        for b in ids:
            if a == b:
                continue
            n = len(mismatch_cells(maps, a, b))
            pairs.append((a, b, n))
            total += n
    return ids, maps, pairs, total


def standalone_report():
    doc = load_frames()
    houses = load_houses()

    ids, maps, pairs, total_all = analyse(doc, houses)
    for fid in ids:
        free = sum(1 for row in maps[fid] for v in row if v)
        print('FRAME %s standable_tiles=%d solid_tiles=%d' % (fid, free, GW * GH - free))
    print()

    _, _, pairs_nh, total_nh = analyse(doc, houses, lambda s: s.get('type') != 'house')
    _, _, pairs_dr, total_dr = analyse(doc, houses, is_dress_shape)

    print('== 既有债（口径 A：全部实心形状，含 house）==')
    for a, b, n in pairs:
        if n:
            print('  PAIR %s -> %s MISMATCH=%d' % (a, b, n))
    print('  MISMATCH=%d' % total_all)
    print()
    print('== 既有债（口径 B：不含 house，即任务书说的 8 格差额）==')
    _, maps_nh, _, _ = analyse(doc, houses, lambda s: s.get('type') != 'house')
    for a, b, n in pairs_nh:
        if n:
            cells = mismatch_cells(maps_nh, a, b)
            print('  PAIR %s -> %s MISMATCH=%d cells=%s' % (a, b, n, cells))
    print('  MISMATCH_NO_HOUSE=%d' % total_nh)
    print()
    print('== 本次新增装饰（山/围栏/空房，逐格必须五帧一致）==')
    for a, b, n in pairs_dr:
        if n:
            print('  PAIR %s -> %s MISMATCH=%d cells=%s'
                  % (a, b, n, mismatch_cells(analyse(doc, houses, is_dress_shape)[1], a, b)[:12]))
    print('  MISMATCH_DRESS=%d' % total_dr)
    print()

    # ---- 田块重叠（NEW-4）：本次新增装饰的实心格 ∩ 田块格
    field = set()
    for f in doc['frames']:
        for s in f.get('shapes', []):
            if (s.get('type') == 'rect' and (s.get('label') or '') == ''
                    and not s.get('road') and s.get('solid') is False):
                x, y, w, h = s['rect']
                for gy in range(int(y // TILE), int((y + h - 1) // TILE) + 1):
                    for gx in range(int(x // TILE), int((x + w - 1) // TILE) + 1):
                        field.add((gx, gy))
    dress_cells = set()
    for f in doc['frames']:
        for s in f.get('shapes', []):
            if is_dress_shape(s):
                for gx, gy in _shape_cells(s, houses):
                    dress_cells.add((gx, gy))
    overlap = dress_cells & field
    print('== 田块重叠（NEW-4）==')
    print('  OVERLAP_FIELD=%d %s' % (len(overlap), sorted(overlap)[:12]))
    print('  DRESS_SOLID_CELLS=%d FIELD_CELLS=%d' % (len(dress_cells), len(field)))
    return total_dr + len(overlap)


def _shape_cells(s, houses):
    """单个 shape 在格心 probe 口径下压住的格。"""
    rects = solid_rects_of_frame({'shapes': [s]}, houses)
    out = []
    for gy in range(GH):
        for gx in range(GW):
            if not is_free(rects, gx * TILE + TILE / 2.0, gy * TILE + TILE / 2.0):
                out.append((gx, gy))
    return out


if __name__ == '__main__':
    sys.exit(0 if standalone_report() == 0 else 2)