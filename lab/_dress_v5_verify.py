# -*- coding: utf-8 -*-
"""dress v5 —— 厚边山体（修房屋侵占 / 封口 / 空房散开）：生成 + 逐格门禁 V5-1..V5-5。

用法：
  python lab/_dress_v5_verify.py --free   # 打印禁入图 ASCII + 空房候选（不写盘）
  python lab/_dress_v5_verify.py --dry    # 算 plan，打印每边厚度/空房，不写盘
  python lab/_dress_v5_verify.py --gen    # 文本级 span 编辑写入 data/frames.json，再跑 V5-1..V5-5

设计要点（和 v4 的区别）：
  · **禁入图来自引擎**：`lab/_solids_<frame>.json` 是 `lab/_dump_solids.gd` 在
    「已临时剥掉 v4 崖/空房」的 frames.json 上导出的 `fr.solid_rects`（房屋马蹄印已展开）。
    本脚本不再自己解析 houses_data.json 的 wings/partitions/doors。
    这些 dump 必须由下面三步产出（见 docs/FEEDBACK-dress-v5.md §复现）：
        python lab/_strip_dress.py --strip
        godot --headless -s res://lab/_dump_solids.gd
        python lab/_strip_dress.py --restore
    dump 里记录了 shapes 计数，脚本会校验（对不上就 STALE_DUMP 退出），防止拿 v5 自己的
    产物当禁入图（循环论证）。
  · 禁入图 KEEP0 = 五帧 solid_rects(28px probe) ∪ 道路 ∪ 热点±1 ∪ NPC±1 ∪ start ∪ 历史跨帧差异格。
    K = KEEP0 的 8 邻膨胀 1 格。山体只沿「∉K」往里长（内缘贴着 1 格缓冲区），
    封口处允许落在缓冲里（只需 ∉KEEP0），否则 1 格宽的路廊永远封不死。
  · 厚度从边界往里数，遇到第一个 K 格就停；不足 2 格而边界又不是既有实心 → 强制 2 格封死。
  · 为了让「新增实心 ∩ 道路 = 0」成立，道路在三个山口处做**文本级截短**（删整块 / 改数字），
    道路是 solid:false，截短不改 freemap、不改历史债。
"""
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _dress_verify as DV
import _dress_v4_verify as V4

TILE = 32
GW, GH = 150, 112
SEED = 20261101
LAB = os.path.dirname(os.path.abspath(__file__))
ROOT = DV.ROOT
FRAMES_PATH = DV.FRAMES_PATH
NPCS_PATH = os.path.join(ROOT, 'data', 'npc.json')

NEW_LABELS = ('崖', '空房')
DROP_LABELS = V4.DROP_LABELS
START = (64, 58)

# dump 的 (shapes, solid_rects) 指纹：必须是「剥掉 v4 dress」的版本
EXPECT_DUMP = {
    'a1_1926': (240, 304),
    'a2_1951': (242, 365),
    'a3_1976': (225, 445),
    'a4_2001': (22, 715),
    'a5_2026': (22, 900),
}
FRAME_IDS = ['a1_1926', 'a2_1951', 'a3_1976', 'a4_2001', 'a5_2026']

# 山口截断区（1 格路廊贴在地图边界上的那几格）
Z_W = {(gx, gy) for gy in (46, 47, 50, 51, 52, 53) for gx in (0, 1)}
Z_E = {(gx, gy) for gy in (46, 47, 50, 51, 52, 53) for gx in (148, 149)}
Z_S = {(gx, gy) for gx in (62, 63, 64, 65) for gy in (110, 111)}
ZONE = Z_W | Z_E | Z_S

# 道路截短配方：(原 rect) -> [(分量下标, 增量)]。只用于恰好贴边界的那两块。
RECT_RECIPES = {
    (0, 1600, 1744, 128): [(0, 64), (2, -64)],     # 西：0..1744 -> 64..1744
    (2352, 1600, 2448, 128): [(2, -64)],           # 东：2352..4800 -> 2352..4736
}
POLY_Y_CLAMP = 3520                                 # 南：竖路面 bottom 3600 -> 3520

IND = V4._IND
NL = '\n'


# ---------------------------------------------------------------- dump / 禁入图
def load_dumps():
    out = {}
    for fid in FRAME_IDS:
        p = os.path.join(LAB, '_solids_%s.json' % fid)
        if not os.path.exists(p):
            raise SystemExit('MISSING_DUMP %s（先按文件头三步重新导出）' % p)
        with open(p, 'r', encoding='utf-8') as fh:
            d = json.load(fh)
        got = (int(d['shapes']), len(d['solid_rects']))
        if got != EXPECT_DUMP[fid]:
            raise SystemExit('STALE_DUMP %s shapes/solids=%s expect=%s'
                             % (fid, got, EXPECT_DUMP[fid]))
        d['rects'] = [(float(a), float(b), float(c), float(dd)) for a, b, c, dd in d['solid_rects']]
        out[fid] = d
    return out


def dilate(cells):
    out = set()
    for gx, gy in cells:
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                out.add((gx + dx, gy + dy))
    return out


def is_road(sd):
    return bool(sd.get('road')) or '路' in str(sd.get('label', ''))


def truncate_shapes(shapes):
    """道路截短（内存 dict 版）；返回 (新列表, 删掉数, 改过数)。"""
    out, removed, patched = [], 0, 0
    for s in shapes:
        if not is_road(s):
            out.append(s)
            continue
        cells = V4.cells_center([s], require_solid=False)
        if not (cells & ZONE):
            out.append(s)
            continue
        if cells <= ZONE:
            removed += 1
            continue
        st = s.get('type')
        if st == 'rect' and tuple(s['rect']) in RECT_RECIPES:
            nr = list(s['rect'])
            for i, dv in RECT_RECIPES[tuple(nr)]:
                nr[i] += dv
            s2 = dict(s)
            s2['rect'] = nr
            got = V4.cells_center([s2], require_solid=False)
            if got & ZONE:
                raise SystemExit('RECT_TRUNC_LEFTOVER %s %s' % (nr, sorted(got & ZONE)))
            out.append(s2)
            patched += 1
            continue
        if st == 'polygon':
            pts = [[p[0], min(int(p[1]), POLY_Y_CLAMP)] for p in s['points']]
            s2 = dict(s)
            s2['points'] = pts
            got = V4.cells_center([s2], require_solid=False)
            if got & ZONE:
                raise SystemExit('POLY_TRUNC_LEFTOVER %s' % sorted(got & ZONE)[:8])
            out.append(s2)
            patched += 1
            continue
        raise SystemExit('ROAD_TRUNC_UNKNOWN %s %s' % (st, s))
    return out, removed, patched


def build_keep0():
    dumps = load_dumps()
    solids_union, per_solids = set(), {}
    for fid, d in dumps.items():
        c = V4._raster(d['rects'], True)
        per_solids[fid] = c
        solids_union |= c

    doc = DV.load_frames()
    houses = DV.load_houses()

    road = set()
    trunc_log = {}
    for f in doc['frames']:
        shapes, rn, pn = truncate_shapes(f['shapes'])
        trunc_log[f['id']] = (rn, pn)
        for s in shapes:
            if is_road(s):
                road |= V4.cells_center([s], require_solid=False)

    hot = set()
    for fid, d in dumps.items():
        for h in d['hotspots']:
            gx, gy = int(h['pos'][0]) // TILE, int(h['pos'][1]) // TILE
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    hot.add((gx + dx, gy + dy))

    npc = set()
    with open(NPCS_PATH, 'rb') as fh:
        nd = json.loads(fh.read().decode('utf-8'))
    for n in nd.get('npcs', []):
        p = n.get('pos', [0, 0])
        gx, gy = int(p[0]) // TILE, int(p[1]) // TILE
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                npc.add((gx + dx, gy + dy))

    # 历史跨帧差异格：盖住就会改动 MISMATCH / MISMATCH_NO_HOUSE
    ids, maps, _pairs, _tot = DV.analyse(doc, houses)
    debt = set(V4.BASELINE_DEBT_CELLS)
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            debt |= set(DV.mismatch_cells(maps, ids[i], ids[j]))

    keep0 = solids_union | road | hot | npc | {START} | debt
    content = solids_union | road | hot | npc | {START}
    return {
        'doc': doc, 'houses': houses, 'dumps': dumps,
        'per_solids': per_solids, 'solids_union': solids_union,
        'road': road, 'hot': hot, 'npc': npc, 'debt': debt,
        'content': content, 'dist': _dist_to(content),
        'keep0': keep0, 'K': dilate(keep0), 'trunc_log': trunc_log,
    }


# ---------------------------------------------------------------- 山体
def plan_walls(w):
    keep0, solids_union = w['keep0'], w['solids_union']
    content = w['content']
    west_t = V4._jogs(GH, 12, 2, random.Random(SEED + 1))
    east_t = V4._jogs(GH, 15, 2, random.Random(SEED + 2))
    south_t = V4._jogs(GW, 20, 2, random.Random(SEED + 3))
    BUF = 4            # 环内缘到最近可玩内容的缓冲格数（作者要求）
    squeezed = []      # (side, idx)：内容离边界 < 6 格，只能贴边封
    room_w, room_e, room_s = [GW] * GH, [GW] * GH, [GH] * GW

    def depth(profile, idx, cellof, room_out):
        room0 = 0
        while room0 < 60 and cellof(room0) not in content:
            room0 += 1
        room4 = 0                 # 前 room4 格的 8 邻距离都 >= BUF
        while room4 < 60 and w['dist'].get(cellof(room4), 999) >= BUF:
            room4 += 1
        room_out[idx] = room0
        t = min(profile[idx], room4)
        if t < 2:
            t = min(2, room0)     # 被既有内容夹住：贴边封，缓冲让位
            if room0 >= 2:
                squeezed.append((idx, room0))
        return t

    west_e = [depth(west_t, gy, (lambda d, gy=gy: (d, gy)), room_w) for gy in range(GH)]
    east_e = [depth(east_t, gy, (lambda d, gy=gy: (GW - 1 - d, gy)), room_e) for gy in range(GH)]
    south_e = [depth(south_t, gx, (lambda d, gx=gx: (gx, GH - 1 - d)), room_s) for gx in range(GW)]

    cells = set()
    for gy in range(GH):
        for gx in range(west_e[gy]):
            cells.add((gx, gy))
        for k in range(east_e[gy]):
            cells.add((GW - 1 - k, gy))
    for gx in range(GW):
        for k in range(south_e[gx]):
            cells.add((gx, GH - 1 - k))

    bad = cells & keep0
    if bad:
        raise SystemExit('WALL_ON_KEEP0 n=%d %s' % (len(bad), sorted(bad)[:12]))

    polys = []
    polys += _west_polys(west_e)
    polys += _east_polys(east_e)
    polys += _south_polys(south_e)

    for p in polys:
        got = V4.cells_center([{'type': 'polygon', 'points': p['pts'], 'solid': True}])
        if got != p['cells']:
            raise SystemExit('POLY_MISMATCH %s 设计=%d 实际=%d 差=%s'
                             % (p['name'], len(p['cells']), len(got),
                                sorted(got ^ p['cells'])[:8]))
    designed = set()
    for p in polys:
        designed |= p['cells']
    if designed != cells:
        raise SystemExit('POLY_UNION_MISMATCH %d vs %d' % (len(designed), len(cells)))
    return polys, cells, {'west': west_e, 'east': east_e, 'south': south_e,
                          'room_w': room_w, 'room_e': room_e, 'room_s': room_s,
                          'squeezed': squeezed}


def _west_polys(e):
    out = []
    runs = V4._runs(e)
    for n, (i0, i1) in enumerate(runs):
        d = {i: e[i] for i in range(i0, i1 + 1)}
        pts = [(0, i0 * TILE), (d[i0] * TILE, i0 * TILE)]
        for gy in range(i0, i1):
            y = (gy + 1) * TILE
            pts.append((d[gy] * TILE, y))
            if d[gy + 1] != d[gy]:
                pts.append((d[gy + 1] * TILE, y))
        pts.append((d[i1] * TILE, (i1 + 1) * TILE))
        pts.append((0, (i1 + 1) * TILE))
        cells = {(gx, gy) for gy in range(i0, i1 + 1) for gx in range(0, d[gy])}
        out.append({'side': 'west', 'cells': cells, 'pts': pts,
                    'name': '山体-西%s' % ('' if len(runs) == 1 else str(n + 1))})
    return out


def _east_polys(e):
    out = []
    runs = V4._runs(e)
    W = GW * TILE
    for n, (i0, i1) in enumerate(runs):
        d = {i: e[i] for i in range(i0, i1 + 1)}
        s = {i: GW - d[i] for i in d}       # 内缘所在列
        pts = [(W, i0 * TILE), (s[i0] * TILE, i0 * TILE)]
        for gy in range(i0, i1):
            y = (gy + 1) * TILE
            pts.append((s[gy] * TILE, y))
            if s[gy + 1] != s[gy]:
                pts.append((s[gy + 1] * TILE, y))
        pts.append((s[i1] * TILE, (i1 + 1) * TILE))
        pts.append((W, (i1 + 1) * TILE))
        cells = {(gx, gy) for gy in range(i0, i1 + 1) for gx in range(s[gy], GW)}
        out.append({'side': 'east', 'cells': cells, 'pts': pts,
                    'name': '山体-东%s' % ('' if len(runs) == 1 else str(n + 1))})
    return out


def _south_polys(e):
    out = []
    runs = V4._runs(e)
    H = GH * TILE
    for n, (i0, i1) in enumerate(runs):
        d = {i: e[i] for i in range(i0, i1 + 1)}
        s = {i: GH - d[i] for i in d}
        pts = [(i0 * TILE, s[i0] * TILE)]
        for gx in range(i0, i1):
            x = (gx + 1) * TILE
            pts.append((x, s[gx] * TILE))
            if s[gx + 1] != s[gx]:
                pts.append((x, s[gx + 1] * TILE))
        pts.append(((i1 + 1) * TILE, s[i1] * TILE))
        pts.append(((i1 + 1) * TILE, H))
        pts.append((i0 * TILE, H))
        cells = {(gx, gy) for gx in range(i0, i1 + 1) for gy in range(s[gx], GH)}
        out.append({'side': 'south', 'cells': cells, 'pts': pts,
                    'name': '山体-南%s' % ('' if len(runs) == 1 else str(n + 1))})
    return out


# ---------------------------------------------------------------- 边界房（环的一部分）
BUF = 4      # 环内缘到最近可玩内容的缓冲格数


def enum_slots(prof):
    """列出「背面贴山、门朝内」的边界房槽位。返回 dict 列表。"""
    out = []
    for side, arr, rooms, n in (('east', prof['east'], prof['room_e'], GH),
                                ('west', prof['west'], prof['room_w'], GH),
                                ('south', prof['south'], prof['room_s'], GW)):
        i = 0
        while i < n:
            t, avail = arr[i], rooms[i] - BUF - arr[i]
            j = i
            while j + 1 < n and arr[j + 1] == t and rooms[j + 1] - BUF - arr[j + 1] == avail:
                j += 1
            if avail >= 4 and (j - i + 1) >= 4:
                out.append({'side': side, 'i0': i, 'i1': j, 't': t, 'avail': avail})
            i = j + 1
    return out


# 手选（以「补环」为准：东侧 gx126..133 一带 + 南侧两段 + 西侧一段）
PICKS = [
    # (side, i0, 长度, 进深)
    ('east', 20, 6, 4),      # 东北，gx132..135 gy20..25
    ('east', 27, 6, 4),      # 东北偏中，gx130..133 gy27..32
    ('east', 60, 6, 4),      # 正东，gx132..135 gy60..65
    ('east', 84, 6, 4),      # 东南，gx131..134 gy84..89
    ('south', 72, 6, 4),     # 正南，gx72..77 gy87..90
    ('south', 118, 7, 4),    # 东南偏南，gx118..124 gy88..91
]


def place_boundary_houses(w, wall_cells, prof):
    """边界房 = 环的一段：外缘贴山体内缘，门朝内。"""
    out = []
    for k, (side, i0, ln, dep) in enumerate(PICKS):
        if side == 'east':
            t = prof['east'][i0]
            gx0, gy0, ww, hh = GW - t - dep, i0, dep, ln
            facing = 'west'
        elif side == 'west':
            t = prof['west'][i0]
            gx0, gy0, ww, hh = t, i0, dep, ln
            facing = 'east'
        else:
            t = prof['south'][i0]
            gx0, gy0, ww, hh = i0, GH - t - dep, ln, dep
            facing = 'north'
        cells = {(x, y) for y in range(gy0, gy0 + hh) for x in range(gx0, gx0 + ww)}
        bad = cells & (w['keep0'] | wall_cells)
        if bad:
            raise SystemExit('BHOUSE_BLOCKED %s %s' % (side, sorted(bad)[:12]))
        # 背贴山：外缘外侧必须紧邻墙格
        back = {'east': {(gx0 + ww, y) for y in range(gy0, gy0 + hh)},
                'west': {(gx0 - 1, y) for y in range(gy0, gy0 + hh)},
                'south': {(x, gy0 + hh) for x in range(gx0, gx0 + ww)}}[side]
        if not back <= wall_cells:
            raise SystemExit('BHOUSE_NOT_BACKED %s %s' % (side, sorted(back - wall_cells)[:8]))
        # 门前留 4 格
        front = {'east': {(gx0 - 1, y) for y in range(gy0, gy0 + hh)},
                 'west': {(gx0 + ww, y) for y in range(gy0, gy0 + hh)},
                 'south': {(x, gy0 - 1) for x in range(gx0, gx0 + ww)}}[side]
        if front & w['keep0']:
            raise SystemExit('BHOUSE_FRONT_TIGHT %s %s' % (side, sorted(front & w['keep0'])[:8]))
        out.append({'name': '边界房%d' % (k + 1), 'side': side,
                    'rect': [gx0 * TILE, gy0 * TILE, ww * TILE, hh * TILE],
                    'gx': gx0, 'gy': gy0, 'w': ww, 'h': hh,
                    'facing': facing, 'cells': cells})
    return out


# ---------------------------------------------------------------- 文本写回
def _poly_text(p):
    bb = V4.bbox_of(p['cells'])
    note = 'v5 厚边山体 · %s gx%d..%d gy%d..%d' % (p['name'], bb[0], bb[2], bb[1], bb[3])
    return ('{\n%s  "type": "polygon",\n%s  "points": [\n%s\n%s  ],\n'
            '%s  "solid": true,\n%s  "label": "崖",\n%s  "color": "#5d5346",\n'
            '%s  "note": "%s"\n%s}'
            % (IND, IND, V4._fmt_pts(p['pts']), IND, IND, IND, IND, IND, note, IND))


def _house_text(h):
    bb = (h['gx'], h['gy'], h['gx'] + h['w'] - 1, h['gy'] + h['h'] - 1)
    note = 'v5 装饰空房 · %s gx%d..%d gy%d..%d' % (h['name'], bb[0], bb[2], bb[1], bb[3])
    r = h['rect']
    return ('{\n%s  "type": "rect",\n%s  "rect": [%d,%d,%d,%d],\n'
            '%s  "solid": true,\n%s  "label": "空房",\n%s  "color": "#6b5b4a",\n'
            '%s  "facing": "%s",\n%s  "note": "%s"\n%s}'
            % (IND, IND, r[0], r[1], r[2], r[3], IND, IND, IND, IND, h['facing'], IND, note, IND))


def _is_dress(sd):
    return str(sd.get('label', '')) in DROP_LABELS or \
        str(sd.get('note', '')).startswith(('v4', 'v5'))


def _patch_elem(text, enode, edits):
    st, en = enode['start'], enode['end']
    sub = text[st:en]
    for a, b, rep in sorted(edits, key=lambda t: -t[0]):
        sub = sub[:a - st] + rep + sub[b - st:]
    return sub


def _road_edits(text, enode, sd):
    """返回 (action, edits)：action in ('keep','drop','patch')。"""
    if not is_road(sd):
        return 'keep', []
    cells = V4.cells_center([sd], require_solid=False)
    if not (cells & ZONE):
        return 'keep', []
    if cells <= ZONE:
        return 'drop', []
    st = sd.get('type')
    edits = []
    if st == 'rect' and tuple(sd['rect']) in RECT_RECIPES:
        arr = enode['items']['rect']['items']
        for i, dv in RECT_RECIPES[tuple(sd['rect'])]:
            edits.append((arr[i]['start'], arr[i]['end'], str(int(sd['rect'][i]) + dv)))
        return 'patch', edits
    if st == 'polygon':
        pts = enode['items']['points']['items']
        for i, pt in enumerate(sd['points']):
            if int(pt[1]) > POLY_Y_CLAMP:
                yn = pts[i]['items'][1]
                edits.append((yn['start'], yn['end'], str(POLY_Y_CLAMP)))
        return 'patch', edits
    raise SystemExit('ROAD_EDIT_UNKNOWN %s' % sd)


def write_frames(polys, houses_out):
    text = V4._load_text()
    n_before = len(text)
    nl = '\r\n' if '\r\n' in text[:4000] else '\n'
    root, _ = V4.jparse(text, 0)
    farr = root['items']['frames']

    new_texts = [_poly_text(p) for p in polys] + [_house_text(h) for h in houses_out]
    if nl != '\n':
        new_texts = [t.replace('\n', nl) for t in new_texts]

    edits = []
    for fnode in farr['items']:
        snode = fnode['items']['shapes']
        elems = snode['items']
        orig = text[snode['start'] + 1:snode['end'] - 1]
        sep = ',' + nl + IND
        rebuilt = nl + IND + sep.join(text[e['start']:e['end']] for e in elems) + nl + '      '
        if rebuilt != orig:
            raise SystemExit('FORMAT_GUESS_FAIL at %d' % snode['start'])
        parts, drop, patch = [], 0, 0
        for e in elems:
            sd = V4._sd_of(text, e)
            if _is_dress(sd):
                drop += 1
                continue
            act, sub = _road_edits(text, e, sd)
            if act == 'drop':
                drop += 1
                continue
            if act == 'patch':
                patch += 1
                parts.append(_patch_elem(text, e, sub))
            else:
                parts.append(text[e['start']:e['end']])
        inner = nl + IND + sep.join(parts + new_texts) + nl + '      '
        edits.append((snode['start'] + 1, snode['end'] - 1, inner))
        print('  frame %-8s keep=%d drop=%d roadpatch=%d add=%d'
              % (fnode['items']['id']['v'], len(parts), drop, patch, len(new_texts)))

    for st, en, rep in sorted(edits, key=lambda t: -t[0]):
        text = text[:st] + rep + text[en:]
    with open(FRAMES_PATH, 'w', encoding='utf-8', newline='') as fh:
        fh.write(text)
    print('WROTE %s (%d -> %d bytes)' % (FRAMES_PATH, n_before, len(text)))


# ---------------------------------------------------------------- 门禁
def _free_map(rects):
    solid = V4._raster(rects, True)
    return {(gx, gy) for gy in range(GH) for gx in range(GW) if (gx, gy) not in solid}


def gates():
    dumps = load_dumps()
    doc = DV.load_frames()
    houses = DV.load_houses()
    frames = doc['frames']
    ok = True

    per_new = []
    for f in frames:
        sds = [s for s in f['shapes'] if str(s.get('label', '')) in NEW_LABELS]
        per_new.append(V4.cells_center(sds))
    new_cells = per_new[0]

    # ---- V5-1 五帧一致
    mism = sum(len(per_new[i] - per_new[j]) for i in range(5) for j in range(5))
    print('== V5-1 五帧一致（label:崖/空房，格心口径）==')
    print('  V5_1_MISMATCH_DRESS=%d  各帧新增格数=%s' % (mism, [len(x) for x in per_new]))
    cliff_n = len(V4.cells_center([s for s in frames[0]['shapes'] if s.get('label') == '崖']))
    house_n = len(V4.cells_center([s for s in frames[0]['shapes'] if s.get('label') == '空房']))
    print('  新增实心格合计=%d（崖 %d + 空房 %d）' % (len(new_cells), cliff_n, house_n))
    ok = ok and mism == 0
    print()

    # ---- V5-2 不压内容
    union_probe, union_center = set(), set()
    frame_rows = []
    for fid in FRAME_IDS:
        d = dumps[fid]
        pr = V4._raster(d['rects'], True)
        ce = V4._raster(d['rects'], False)
        union_probe |= pr
        union_center |= ce
        frame_rows.append((fid, len(new_cells & pr), len(new_cells & ce)))
    print('== V5-2 不压内容（新增实心格 ∩ _dump_solids 禁入图，五帧并集）==')
    print('  V5_2_UNION_PROBE=%d   V5_2_UNION_CENTER=%d'
          % (len(new_cells & union_probe), len(new_cells & union_center)))
    print('  逐帧 fr.solid_rects（probe 28px / 格心）:')
    for fid, a, b in frame_rows:
        print('    %-8s probe=%d  center=%d' % (fid, a, b))
    road = set()
    for f in frames:
        for s in f['shapes']:
            if is_road(s):
                road |= V4.cells_center([s], require_solid=False)
    hot = set()
    npc = set()
    with open(NPCS_PATH, 'rb') as fh:
        nd = json.loads(fh.read().decode('utf-8'))
    for n in nd.get('npcs', []):
        p = n.get('pos', [0, 0])
        gx, gy = int(p[0]) // TILE, int(p[1]) // TILE
        hot |= {(gx + dx, gy + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
    for f in frames:
        for h in f.get('hotspots', []):
            p = h.get('pos') or [0, 0]
            gx, gy = int(p[0]) // TILE, int(p[1]) // TILE
            hot |= {(gx + dx, gy + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
    print('  分项: ROAD=%d  HOTSPOT±1=%d  NPC±1=%d  START=%d'
          % (len(new_cells & road), len(new_cells & hot), len(new_cells & npc),
             len(new_cells & {START})))
    if new_cells & (union_probe | road | hot | npc | {START}):
        ok = False
        print('  例: %s' % sorted(new_cells & (union_probe | road | hot | npc | {START}))[:10])
    else:
        print('  违规=0')
    print()

    # ---- V5-3 封口（BFS 只在五帧都能站的格上走）
    free_maps = [_free_map(DV.solid_rects_of_frame(f, houses)) for f in frames]
    okgrid = set(free_maps[0])
    for fm in free_maps[1:]:
        okgrid &= fm
    start = START if START in okgrid else None
    reach = set()
    if start:
        stack = [start]
        reach.add(start)
        while stack:
            gx, gy = stack.pop()
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                c = (gx + dx, gy + dy)
                if c in okgrid and c not in reach:
                    reach.add(c)
                    stack.append(c)
    border = {c for c in reach if c[0] <= 1 or c[0] >= GW - 2 or c[1] <= 1 or c[1] >= GH - 2}
    free_all = [len(okgrid), len(reach)]
    print('== V5-3 封口（从 start 出发 BFS，只走五帧都能站的格）==')
    print('  start=%s 可站并集=%d 可达=%d' % (START, free_all[0], free_all[1]))
    print('  BORDER_LEAKS=%d  %s' % (len(border), sorted(border)[:12]))
    if border:
        ok = False
    print()

    # ---- V5-4 压田
    field = set()
    for f in frames:
        for s in f.get('shapes', []):
            if (s.get('type') == 'rect' and str(s.get('label', '')) == ''
                    and not s.get('road') and s.get('solid') is False):
                field |= V4.rect_cells(s['rect'])
    ov = new_cells & field
    print('== V5-4 压田（允许，≤1500）==')
    print('  V5_4_FIELD_OVERLAP=%d  FIELD_CELLS=%d' % (len(ov), len(field)))
    by = {}
    for gx, gy in ov:
        by.setdefault(gy // 10, []).append((gx, gy))
    for k in sorted(by):
        xs = [c[0] for c in by[k]]
        print('    gy%02d..%02d: %d 格 gx%d..%d' % (k * 10, k * 10 + 9, len(by[k]),
                                                    min(xs), max(xs)))
    if len(ov) > 1500:
        ok = False
    print()

    # ---- V5-5 历史债
    _, _, _p, tot = DV.analyse(doc, houses)
    _, _, _pnh, tot_nh = DV.analyse(doc, houses, lambda s: s.get('type') != 'house')
    _, _, _pdr, tot_dr = DV.analyse(doc, houses, DV.is_dress_shape)
    print('== V5-5 历史遗留债（lab/_dress_verify.py 口径，改前 6510 / 64）==')
    print('  MISMATCH=%d  MISMATCH_NO_HOUSE=%d  MISMATCH_DRESS=%d' % (tot, tot_nh, tot_dr))
    ok = ok and tot == 6510 and tot_nh == 64
    print()

    # ---- 每帧可站数（给 greybox 对照用）
    stand = [len(fm) for fm in free_maps]
    print('== 参考：每帧 28px probe 可站格 ==')
    print('  %s' % dict(zip(FRAME_IDS, stand)))
    print('  五帧都可站=%d  从 start 可达=%d' % (len(okgrid), len(reach)))
    print('  最新一帧(a5) 可站=%d' % len(free_maps[-1]))
    print()
    print('V5_ALL_OK=%s' % ok)
    return ok


# ---------------------------------------------------------------- 辅助输出
def _dist_to(src):
    from collections import deque
    dist = {}
    dq = deque()
    for c in src:
        dist[c] = 0
        dq.append(c)
    while dq:
        cx, cy = dq.popleft()
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if not dx and not dy:
                    continue
                n = (cx + dx, cy + dy)
                if 0 <= n[0] < GW and 0 <= n[1] < GH and n not in dist:
                    dist[n] = dist[cx, cy] + 1
                    dq.append(n)
    return dist


def ring_report(w, wall_cells, houses_out):
    """边界环体检：环内缘到最近可玩内容 / 禁入格的切比雪夫距离。"""
    ring = set(wall_cells)
    for h in houses_out:
        ring |= h['cells']
    content = w['solids_union'] | w['road'] | w['hot'] | w['npc'] | {START}
    dist = _dist_to(content)
    dist_all = _dist_to(w['keep0'])
    inner = set()
    for (gx, gy) in ring:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (gx + dx, gy + dy) not in ring:
                inner.add((gx, gy))
                break

    def side_of(c):
        gx, gy = c
        if gx * 3 < GW:
            return 'west'
        if gx * 3 > GW * 2:
            return 'east'
        return 'south'

    print('== 边界环体检 ==')
    print('  环格=%d（山体 %d + 边界房 %d）  内缘格=%d'
          % (len(ring), len(wall_cells), len(ring) - len(wall_cells), len(inner)))
    for name, dd in (('可玩内容(solids+road+hot+npc+start)', dist),
                     ('禁入图 KEEP0(含跨帧差异格)', dist_all)):
        vals = sorted(dd.get(c, 999) for c in inner)
        buckets = {}
        for v in vals:
            buckets[v] = buckets.get(v, 0) + 1
        print('  [%s] min/中位/max = %d/%d/%d  分布=%s'
              % (name, vals[0], vals[len(vals) // 2], vals[-1],
                 dict(sorted(buckets.items())[:8])))
    short = sorted(c for c in inner if dist.get(c, 999) < BUF)
    print('  到可玩内容缓冲 < %d 的内缘格: %d / %d' % (BUF, len(short), len(inner)))
    for side in ('west', 'south', 'east'):
        cs = [c for c in short if side_of(c) == side]
        if not cs:
            continue
        print('    %-5s %3d 格  gy=%s  gx=%d..%d'
              % (side, len(cs), _runs_flat(sorted({c[1] for c in cs})),
                 min(c[0] for c in cs), max(c[0] for c in cs)))
    print()


def _runs_flat(vals):
    if not vals:
        return ''
    out, i = [], 0
    while i < len(vals):
        j = i
        while j + 1 < len(vals) and vals[j + 1] == vals[j] + 1:
            j += 1
        out.append('%d' % vals[i] if i == j else '%d-%d' % (vals[i], vals[j]))
        i = j + 1
    return ','.join(out)


def ascii_map(w, wall_cells, houses_out):
    hcells = set()
    for h in houses_out:
        hcells |= h['cells']
    lines = []
    for gy in range(0, GH):
        row = []
        for gx in range(GW):
            c = (gx, gy)
            if c in hcells:
                ch = 'H'
            elif c in wall_cells:
                ch = 'W'
            elif c in w['solids_union']:
                ch = '#'
            elif c in w['road']:
                ch = '='
            elif c in w['hot'] or c in w['npc']:
                ch = '*'
            else:
                ch = '.'
            row.append(ch)
        lines.append('%3d %s' % (gy, ''.join(row)))
    return '\n'.join(lines)


def main(argv):
    w = build_keep0()
    print('== 禁入图 ==')
    print('  |solids_union|=%d  |road|=%d  |hot|=%d  |npc|=%d  |debt|=%d  |KEEP0|=%d  |K|=%d'
          % (len(w['solids_union']), len(w['road']), len(w['hot']), len(w['npc']),
             len(w['debt']), len(w['keep0']), len(w['K'])))
    print('  道路截短: %s' % {k: '删%d/改%d' % v for k, v in w['trunc_log'].items()})
    print()

    polys, wall_cells, prof = plan_walls(w)
    print('== 山体 ==')
    for p in polys:
        bb = V4.bbox_of(p['cells'])
        print('  %-10s %5d 格 gx%d..%d gy%d..%d pts=%d'
              % (p['name'], len(p['cells']), bb[0], bb[2], bb[1], bb[3], len(p['pts'])))
    print('  被夹住（内容离边界 < %d+2 格，贴边封）: %d 段 %s'
          % (BUF, len(prof['squeezed']), prof['squeezed'][:8]))
    print('  厚度: 西 min/max=%d/%d  东=%d/%d  南=%d/%d'
          % (min(prof['west']), max(prof['west']), min(prof['east']), max(prof['east']),
             min(prof['south']), max(prof['south'])))
    print()
    print('== 边界房槽位（背贴山 / 门朝内 / 门前留 %d 格）==' % BUF)
    for s in enum_slots(prof):
        print('  %-5s i=%d..%d t=%d avail=%d'
              % (s['side'], s['i0'], s['i1'], s['t'], s['avail']))
    print()

    houses_out = place_boundary_houses(w, wall_cells, prof)
    print('== 边界房（环的一段）==')
    for h in houses_out:
        print('  %-7s %3d 格 %-5s gx%d..%d gy%d..%d facing=%s'
              % (h['name'], len(h['cells']), h['side'], h['gx'], h['gx'] + h['w'] - 1,
                 h['gy'], h['gy'] + h['h'] - 1, h['facing']))
    print()

    if '--ring' in argv:
        ring_report(w, wall_cells, houses_out)
        return 0

    if '--free' in argv:
        with open(os.path.join(LAB, '_v5_free.txt'), 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(ascii_map(w, wall_cells, houses_out))
        print('ASCII -> lab/_v5_free.txt')
        return 0

    if '--gen' in argv:
        write_frames(polys, houses_out)
        print()
        return 0 if gates() else 2
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))