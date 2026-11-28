# -*- coding: utf-8 -*-
"""v6 任务2：删除 v5 崖/空房 后重建边界环（山体），并回写 frames.json。

禁入图（五帧并集）= 引擎 solid_rects（28px probe 口径）∪ 每座房屋 lot 包围盒外扩 2 格
                   ∪ hotspot ±1 格 ∪ 12 个 NPC ±1 格 ∪ 出生点格
山体从西/东/南三边往里长（北边由河封死），逐行/逐列深度 = min(BASE + jog, 到首个禁入格的距离)，
jog 用固定 seed 的 5..9 格一跳的 {-1,0,1,2}，重跑逐字节一致。

东街连排：(137..138) × (y40..44) 共 10 格并入东侧山体 —— 这是唯一越过 lots+2 的接线，
          用来把 empty_e3 东墙（gx136）和东边界墙连上（任务 3 的「东端接东边界墙」）。

道路：被山体压住的 a1-a3 路面瓦删除；a4/a5 长路 rect 与南向路 polygon 按山体内缘裁剪。
用法: python lab/_v6_ring.py [--dry]
"""
import json
import os
import random
import re
import sys
from collections import deque

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'lab'))
import _dress_v4_verify as V4  # noqa: E402
import _dress_verify as DV  # noqa: E402
from _shift_x import array_objects  # noqa: E402

TILE, GW, GH = 32, 150, 112
SEED = 20261101
BASE_W, BASE_E, BASE_S = 10, 12, 20
JOGS = (-1, 0, 1, 2)
CONN_X0, CONN_X1, CONN_Y0, CONN_Y1 = 137, 138, 40, 44

P = os.path.join(ROOT, 'data', 'frames.json')
COLOR = '#5d5346'
NOTE = ('v6 边界环 · 山体-%s（按房屋 lot+2 / 热点 / NPC / 出生点让位，'
        '内缘 5~9 格一跳 ±1~2 确定性起伏）')


# ---------------------------------------------------------------- 数据装载
def load():
    text = open(P, encoding='utf-8').read()
    d = json.loads(text)
    houses = {h['id']: h for h in json.load(
        open(os.path.join(ROOT, '_ref', 'houses', 'houses_data.json'), encoding='utf-8'))}
    npcs = json.load(open(os.path.join(ROOT, 'data', 'npc.json'), encoding='utf-8'))['npcs']
    dumps = {}
    for f in d['frames']:
        dumps[f['id']] = json.load(open(
            os.path.join(ROOT, 'lab', '_solids_%s.json' % f['id']), encoding='utf-8'))
    return text, d, houses, npcs, dumps


def cell_of(px, py):
    return int(px // TILE), int(py // TILE)


def blocked_of(dump):
    return V4._raster([tuple(r) for r in dump['solid_rects']], True)


def lot2_cells(f, houses):
    out = set()
    for sd in f['shapes']:
        if sd.get('type') != 'house':
            continue
        hd = houses[sd['id']]
        lx, ly, lx1, ly1 = hd['lot']
        gx0, gy0 = cell_of(sd['pos'][0], sd['pos'][1])
        for gy in range(gy0 + ly - 2, gy0 + ly1 + 3):
            for gx in range(gx0 + lx - 2, gx0 + lx1 + 3):
                out.add((gx, gy))
    return out


def spot3(px, py):
    gx, gy = cell_of(px, py)
    return {(gx + dx, gy + dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1)}


def road_shapes(f):
    out = []
    for sd in f['shapes']:
        if sd.get('type') == 'house':
            continue
        if sd.get('road') or '路' in str(sd.get('label', '')):
            out.append(sd)
    return out


# ---------------------------------------------------------------- 深度表
def jog(n, seed_off):
    rng = random.Random(SEED + seed_off)
    out = [0] * n
    i = 0
    while i < n:
        run, v = rng.randint(5, 9), rng.choice(JOGS)
        for j in range(i, min(n, i + run)):
            out[j] = v
        i += run
    return out


def depths(forbid, side):
    """返回每行/列的深度（0 = 该边已经是实心，不长）。"""
    n = GH if side in ('w', 'e') else GW
    lines = []
    for i in range(n):
        f = 0
        while f < n:
            if side == 'w':
                c = (f, i)
            elif side == 'e':
                c = (GW - 1 - f, i)
            else:
                c = (i, GH - 1 - f)
            if c in forbid:
                break
            f += 1
        lines.append(f)
    js = jog(n, {'w': 0, 'e': 7, 's': 13}[side])
    base = {'w': BASE_W, 'e': BASE_E, 's': BASE_S}[side]
    out = []
    for i, f in enumerate(lines):
        out.append(0 if f == 0 else max(1, min(base + js[i], f)))
    return out


def forbid_of():
    """禁入图（五帧并集）：引擎实心 ∪ 房屋 lot+2 ∪ 热点±1 ∪ NPC±1 ∪ 起手格。

    供 _v6_ring.main() 与 lab/_v6_shots.py 共用，保证出图与生成长的是同一张禁入图。
    """
    text, d, houses, npcs, dumps = load()
    forbid = set()
    for f in d['frames']:
        fid = f['id']
        forbid |= blocked_of(dumps[fid]) | lot2_cells(f, houses)
        if f['hotspots']:
            forbid |= set().union(*[spot3(*h['pos']) for h in f['hotspots']])
        mine = [n for n in npcs if n['frame'] == fid]
        if mine:
            forbid |= set().union(*[spot3(*n['pos']) for n in mine])
    forbid.add(cell_of(d['start_pos'][0], d['start_pos'][1]))
    return forbid


def build_cells(dw, de, ds):
    out = set()
    for y in range(GH):
        for x in range(dw[y]):
            out.add((x, y))
        for x in range(GW - de[y], GW):
            out.add((x, y))
    for x in range(GW):
        for y in range(GH - ds[x], GH):
            out.add((x, y))
    return out


# ---------------------------------------------------------------- 多边形
def poly_west(dw):
    polys = []
    y = 0
    while y < GH:
        if dw[y] == 0:
            y += 1
            continue
        y0 = y
        while y < GH and dw[y] > 0:
            y += 1
        y1 = y - 1
        pts = [(0, y0 * TILE), (0, (y1 + 1) * TILE), (dw[y1] * TILE, (y1 + 1) * TILE)]
        cur = dw[y1] * TILE
        for yy in range(y1, y0 - 1, -1):
            if dw[yy] * TILE != cur:
                pts.append((cur, (yy + 1) * TILE))
                cur = dw[yy] * TILE
                pts.append((cur, (yy + 1) * TILE))
        pts.append((cur, y0 * TILE))
        pts.append((0, y0 * TILE))
        polys.append(pts)
    return polys


def poly_east(de):
    polys = []
    y = 0
    while y < GH:
        if de[y] == 0:
            y += 1
            continue
        y0 = y
        while y < GH and de[y] > 0:
            y += 1
        y1 = y - 1
        pts = [(GW * TILE, y0 * TILE), (GW * TILE, (y1 + 1) * TILE),
               ((GW - de[y1]) * TILE, (y1 + 1) * TILE)]
        cur = (GW - de[y1]) * TILE
        for yy in range(y1, y0 - 1, -1):
            if (GW - de[yy]) * TILE != cur:
                pts.append((cur, (yy + 1) * TILE))
                cur = (GW - de[yy]) * TILE
                pts.append((cur, (yy + 1) * TILE))
        pts.append((cur, y0 * TILE))
        pts.append((GW * TILE, y0 * TILE))
        polys.append(pts)
    return polys


def poly_south(ds):
    polys = []
    x = 0
    while x < GW:
        if ds[x] == 0:
            x += 1
            continue
        x0 = x
        while x < GW and ds[x] > 0:
            x += 1
        x1 = x - 1
        pts = [(x0 * TILE, GH * TILE), ((x1 + 1) * TILE, GH * TILE),
               ((x1 + 1) * TILE, (GH - ds[x1]) * TILE)]
        cur = (GH - ds[x1]) * TILE
        for xx in range(x1, x0 - 1, -1):
            if (GH - ds[xx]) * TILE != cur:
                pts.append(((xx + 1) * TILE, cur))
                cur = (GH - ds[xx]) * TILE
                pts.append(((xx + 1) * TILE, cur))
        pts.append((x0 * TILE, cur))
        pts.append((x0 * TILE, GH * TILE))
        polys.append(pts)
    return polys


def dedupe(pts):
    out = []
    for p in pts:
        if not out or out[-1] != p:
            out.append(p)
    if len(out) > 1 and out[0] == out[-1]:
        out.pop()
    return out


def shape_text(sd):
    """按 v5 风格把 shape 渲染成 frames.json 的缩进文本。"""
    L = ['        {',
         '          "type": "%s",' % sd['type'],
         '          "points": [']
    pts = sd['points']
    for i, (x, y) in enumerate(pts):
        L.append('            [')
        L.append('              %d,' % x)
        L.append('              %d' % y)
        L.append('            ]' + (',' if i < len(pts) - 1 else ''))
    L += ['          ],',
          '          "solid": true,',
          '          "label": "%s",' % sd['label'],
          '          "color": "%s",' % sd['color'],
          '          "note": "%s"' % sd['note'],
          '        }']
    return '\n'.join(L)


# ---------------------------------------------------------------- BFS
def bfs(start, blocked):
    if start in blocked:
        return set()
    seen = {start}
    q = deque([start])
    while q:
        x, y = q.popleft()
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < GW and 0 <= ny < GH and (nx, ny) not in seen and (nx, ny) not in blocked:
                seen.add((nx, ny))
                q.append((nx, ny))
    return seen


def edge_cells():
    return {(x, y) for y in range(GH) for x in range(GW)
            if x <= 1 or x >= GW - 2 or y <= 1 or y >= GH - 2}


def main():
    dry = '--dry' in sys.argv
    text, d, houses, npcs, dumps = load()
    frames = d['frames']
    sc = cell_of(d['start_pos'][0], d['start_pos'][1])

    # 幂等闸：已经长过 v6 环就别再长第二遍（否则 frames.json 会多出 3 个 崖 polygon）。
    # 要重长请先 git checkout data/frames.json（或用 lab/_v6_bak/frames.post_shift.json 重来）。
    if not dry and '--force' not in sys.argv:
        have = sum(1 for f in frames for sd in f['shapes']
                   if sd.get('label') == '崖' and 'v6 边界环' in str(sd.get('note', '')))
        if have:
            print('REFUSE 已存在 %d 个「v6 边界环」崖 polygon，本脚本不幂等；'
                  '重长请先 git checkout data/frames.json（或加 --force 自担风险）' % have)
            return

    per = {}
    for f in frames:
        fid = f['id']
        rs = road_shapes(f)
        per[fid] = {
            'blocked': blocked_of(dumps[fid]),
            'lot2': lot2_cells(f, houses),
            'hot': set().union(*[spot3(*h['pos']) for h in f['hotspots']]) if f['hotspots'] else set(),
            'npc': set().union(*[spot3(*n['pos']) for n in npcs if n['frame'] == fid])
            if [n for n in npcs if n['frame'] == fid] else set(),
            'roads': set().union(*[V4.cells_center([sd], require_solid=False) for sd in rs])
            if rs else set(),
        }

    forbid = set()
    for v in per.values():
        forbid |= v['blocked'] | v['lot2'] | v['hot'] | v['npc']
    forbid.add(sc)

    dw, de, ds = depths(forbid, 'w'), depths(forbid, 'e'), depths(forbid, 's')
    # 东街接线：y40..44 东侧山体多咬 2 格，接到 empty_e3 东墙（gx136）
    for y in range(CONN_Y0, CONN_Y1 + 1):
        de[y] = max(de[y], GW - CONN_X0)
    mountain = build_cells(dw, de, ds)

    conn = {(x, y) for x in range(CONN_X0, CONN_X1 + 1) for y in range(CONN_Y0, CONN_Y1 + 1)}
    print('DEPTH west  min/max/avg %.1f/%.1f/%.2f' % (min(dw), max(dw), sum(dw) / len(dw)))
    print('DEPTH east  min/max/avg %.1f/%.1f/%.2f' % (min(de), max(de), sum(de) / len(de)))
    print('DEPTH south min/max/avg %.1f/%.1f/%.2f' % (min(ds), max(ds), sum(ds) / len(ds)))
    print('MOUNTAIN cells', len(mountain))

    shapes = []
    for tag, polys in (('西', poly_west(dw)), ('东', poly_east(de)), ('南', poly_south(ds))):
        for p in polys:
            shapes.append({'type': 'polygon', 'points': [list(q) for q in dedupe(p)],
                           'solid': True, 'label': '崖', 'color': COLOR, 'note': NOTE % tag})
    print('POLYS', [(s['note'].split('-')[-1][:2], len(s['points'])) for s in shapes])

    got = set()
    for sd in shapes:
        got |= V4._raster(DV.polygon_rects(sd['points']), True)
    print('POLY_RASTER match=%s extra=%d missing=%d' % (
        got == mountain, len(got - mountain), len(mountain - got)))

    fails = 0

    def gate(name, ok, detail=''):
        nonlocal fails
        if not ok:
            fails += 1
        print('%-36s %-4s %s' % (name, 'OK' if ok else 'FAIL', detail))

    for fid, v in per.items():
        over = mountain & (v['blocked'] | v['lot2'] | v['hot'] | v['npc'] | {sc})
        bad = over - conn
        gate('OVERLAP[%s] 新增∩禁入(扣接线)' % fid, not bad, 'n=%d %s' % (len(bad), sorted(bad)[:6]))
        gate('CONNECTOR[%s] 10 格接线全在 e3 lot+2' % fid,
             conn <= v['lot2'] and not (mountain & v['lot2'] - conn),
             'conn_in_l2=%d other_l2=%d' % (len(conn & v['lot2']), len(mountain & v['lot2'] - conn)))
        print('ROAD_OVERLAP[%s] 山体∩道路(裁剪前) n=%d' % (fid, len(mountain & v['roads'])))

    for fid, v in per.items():
        f = [x for x in frames if x['id'] == fid][0]
        b = set()
        for sd in f['shapes']:
            if sd.get('type') != 'house' or not sd['id'].startswith('shen'):
                continue
            hd = houses[sd['id']]
            lx, ly, lx1, ly1 = hd['lot']
            gx0, gy0 = cell_of(sd['pos'][0], sd['pos'][1])
            for gy in range(gy0 + ly - 1, gy0 + ly1 + 2):
                for gx in range(gx0 + lx - 1, gx0 + lx1 + 2):
                    b.add((gx, gy))
        gate('SHEN_LOT1[%s] 左上角 lot+1 内新增实心' % fid, not (mountain & b),
             'n=%d' % len(mountain & b))

    north_free = [x for x in range(GW) if (x, 0) not in per['a5_2026']['blocked']]
    gate('NORTH 第 0 行全实心(河)', not north_free, 'free=%d' % len(north_free))

    for fid, v in per.items():
        blk = v['blocked'] | mountain
        reach = bfs(sc, blk)
        leaks = reach & edge_cells()
        gate('BORDER_LEAKS[%s]' % fid, not leaks, 'leaks=%d reach=%d %s' % (
            len(leaks), len(reach), sorted(leaks)[:4]))

    v5 = per['a5_2026']
    blk5 = v5['blocked'] | mountain
    reach5 = bfs(sc, blk5)
    row_inner = {(x, y) for x in range(107, 137) for y in range(41, 44)}
    gate('EASTROW 连排内部不可达(无穿行缝)', not (reach5 & row_inner),
         'reached=%d' % len(reach5 & row_inner))
    gate('EASTROW 东墙 gx136 与山体 gx137 相接',
         all((136, y) in v5['blocked'] for y in range(41, 44)) and
         all((137, y) in mountain for y in range(41, 44)) and
         (149, 42) in mountain)
    # 北→南穿越：只在连排band内寻路，北侧 (y=37) 到南侧 (y>=45) 必须不通
    band = {(x, y) for x in range(107, 137) for y in range(37, 47)} - blk5
    src = {c for c in band if c[1] == 37}
    dst = {c for c in band if c[1] >= 45}
    seen = set(src)
    q = deque(src)
    while q:
        x, y = q.popleft()
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if (nx, ny) in band and (nx, ny) not in seen:
                seen.add((nx, ny))
                q.append((nx, ny))
    through = seen & dst
    gate('EASTROW 门面不可穿越(N侧→S侧)', not through, 'through=%d %s' % (
        len(through), sorted(through)[:4]))

    stand = GW * GH - len(blk5)
    print('STANDABLE a5 = %d / %d (%.1f%%)' % (stand, GW * GH, 100.0 * stand / (GW * GH)))

    # ---- 道路裁剪 + 山体插入（文本级）
    edits, dels, ins = [], [], []
    body = ',\n'.join([shape_text(sd) for sd in shapes])

    for (flb, frb, fobjs) in array_objects(text, 'frames'):
        for (fs, fe) in fobjs:
            fdict = json.loads(text[fs:fe])
            subs = array_objects(text[fs:fe], 'shapes')
            if not subs:
                continue
            _slb, _srb, objs = subs[0]
            off = fs
            ins.append((fs + objs[-1][1], fs + objs[-1][1], ',\n' + body))
            for (s0, e0) in objs:
                sd = json.loads(text[off + s0:off + e0])
                if sd.get('type') == 'house':
                    continue
                if not (sd.get('road') or '路' in str(sd.get('label', ''))):
                    continue
                cells = V4.cells_center([sd], require_solid=False)
                if not (cells & mountain):
                    continue
                if sd['type'] == 'rect':
                    x, y, w, h = sd['rect']
                    if w >= 1000:
                        rows = range(int(y // TILE), int((y + h - 1) // TILE) + 1)
                        nx = max(x, max(dw[r] for r in rows) * TILE)
                        nx1 = min(x + w, min(GW - de[r] for r in rows) * TILE)
                        if nx1 - nx <= 0:
                            dels.append((off + s0, off + e0))
                            print('DEL rect 全废 %s' % fdict['id'])
                            continue
                        if (nx, nx1 - nx) != (x, w):
                            m = re.search(r'"rect": \[\s*([-\d.]+),\s*([-\d.]+),\s*([-\d.]+)',
                                          text[off + s0:off + e0])
                            fmt = lambda v: str(int(v)) if float(v).is_integer() else str(v)
                            edits.append((off + s0 + m.start(1), off + s0 + m.end(3),
                                          '%s,\n              %s,\n              %s' % (
                                              fmt(nx), fmt(y), fmt(nx1 - nx))))
                            print('CLIP rect[%s] %s..%s -> %s..%s' % (
                                fdict['id'], fmt(x), fmt(x + w), fmt(nx), fmt(nx1)))
                        continue
                    dels.append((off + s0, off + e0))
                elif sd['type'] == 'polygon':
                    pts = sd['points']
                    ys = [p[1] for p in pts]
                    xs = [p[0] for p in pts]
                    if max(ys) >= GH * TILE - 64 and min(ys) > 0:
                        cols = range(int(min(xs) // TILE), int((max(xs) - 1) // TILE) + 1)
                        top = min(GH - ds[c] for c in cols) * TILE
                        if top >= max(ys):
                            dels.append((off + s0, off + e0))
                            print('DEL poly 全废 %s' % fdict['id'])
                            continue
                        print('CLIP poly[%s] y_bottom %d -> %d' % (fdict['id'], max(ys), top))
                        pb = text[off + s0:off + e0]
                        for m in re.finditer(r'\[\s*([-\d.]+),\s*([-\d.]+)\s*\]', pb):
                            if float(m.group(2)) >= top:
                                edits.append((off + s0 + m.start(2), off + s0 + m.end(2), str(top)))
                    else:
                        dels.append((off + s0, off + e0))
                        print('DEL poly 其他 %s' % fdict['id'])
                else:
                    dels.append((off + s0, off + e0))

    print('ROAD del=%d clip=%d' % (len(dels), len(edits)))

    for (s, e) in dels:
        a = text.rfind('\n', 0, s) + 1
        b = e
        while b < len(text) and text[b] in ' \t':
            b += 1
        if b < len(text) and text[b] == ',':
            b += 1
        while b < len(text) and text[b] in '\r\n':
            b += 1
        edits.append((a, b, ''))

    for (s, e, txt) in sorted(edits + ins, reverse=True):
        text = text[:s] + txt + text[e:]

    if dry:
        print('DRY RUN, not written (fails=%d)' % fails)
        return fails
    json.loads(text)
    open(P, 'w', encoding='utf-8', newline='').write(text)
    print('WROTE', P, len(text.split('\n')), 'lines, fails=%d' % fails)
    return fails


if __name__ == '__main__':
    sys.exit(1 if main() else 0)