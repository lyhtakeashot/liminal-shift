# -*- coding: utf-8 -*-
"""dress v4 —— 厚边山体 + 装饰空房：几何生成 + 逐格门禁（V4-1..V4-4）。

用法：
  python lab/_dress_v4_verify.py --dry     # 只算，打印 plan 与四道门禁，不写盘（可反复试）
  python lab/_dress_v4_verify.py --gen     # 把 v4 几何以**文本级 span 编辑**写进 data/frames.json
  python lab/_dress_v4_verify.py           # 同 --dry，额外跑「改动前债」对照

设计（全部确定性，重跑逐字节一致）：
  · 西带 gx0..e(y)-1、东带 gx149..s(y)+1、南带 gy111..t(x)+1 三段 **points 多边形**，
    内缘沿主轴每 5~9 格做一次 ±2 格进退（random.Random(20260901) 固定 seed）。
  · 内缘一律用「所有帧障碍并集」clamp：房间 lot / 既有实心（河·坝·井·槐·池塘）/
    道路 / 热点 / NPC 站位 / 12 格历史跨帧差异点，压到就退。
    ⇒ 道路从地图边界出去的那几行/列自然形成「山口」，V4-2 才能为 0。
  · 同一份 points 数组写五帧（out 文本只生成一次），天然 MISMATCH_DRESS=0。
  · 装饰空房 = rect + label:"空房" + solid:true（不用 type:"house"：house 必须靠
    _ref/houses/houses_data.json 里的 id 才有墙，而 _ref/** 禁改；且 house 即使
    solid:false 也会自动生成 hotspots，与「不进 hotspots」冲突）。见 docs/FEEDBACK-dress-v4.md。

门禁口径（本文件自带，任务书 §3 的定义）：
  V4-1 实心 = 任意 solid:true 的 rect/polygon **覆盖该格中心**；
  V4-2/3 新增格 = 本次新增 label:"崖"/"空房" 的覆盖格。
  历史债 MISMATCH_NO_HOUSE / MISMATCH 用 lab/_dress_verify.py 的既有口径（28×28 probe），
  必须与改动前逐位相同 —— 所以 12 格差异点也被 clamp 掉、不许新墙盖住。
"""
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _dress_verify as DV

TILE = 32
GW, GH = 150, 112
SEED = 20260901
ROOT = DV.ROOT
FRAMES_PATH = DV.FRAMES_PATH
NPCS_PATH = os.path.join(ROOT, 'data', 'npc.json')

NEW_LABELS = ('崖', '空房')
DROP_LABELS = ('崖', '坡肩', '围栏', '空房')

# 改动前 lab/_dress_verify.py 实测（口径 B：不含 house）的 12 个差异格，改了它们数字就会变
BASELINE_DEBT_CELLS = [
    (25, 54), (50, 54), (81, 54), (106, 54),
    (25, 55), (50, 55), (81, 55), (106, 55),
    (63, 25), (64, 25), (63, 26), (64, 26),
]

# ---------------------------------------------------------------- 空的 JSON 定位器
WS = ' \t\r\n'


def _ws(s, i):
    n = len(s)
    while i < n and s[i] in WS:
        i += 1
    return i


def _pstr(s, i):
    st = i
    assert s[i] == '"'
    i += 1
    while s[i] != '"':
        if s[i] == '\\':
            i += 1
        i += 1
    return s[st + 1:i], i + 1


def jparse(s, i):
    i = _ws(s, i)
    c = s[i]
    if c == '{':
        node = {'k': 'o', 'start': i, 'items': {}}
        i = _ws(s, i + 1)
        if s[i] == '}':
            node['end'] = i + 1
            return node, i + 1
        while True:
            i = _ws(s, i)
            key, i = _pstr(s, i)
            i = _ws(s, i)
            assert s[i] == ':', (i, s[i - 20:i + 20])
            v, i = jparse(s, i + 1)
            node['items'][key] = v
            i = _ws(s, i)
            if s[i] == ',':
                i += 1
                continue
            assert s[i] == '}', (i, s[i - 40:i + 40])
            node['end'] = i + 1
            return node, i + 1
    if c == '[':
        node = {'k': 'a', 'start': i, 'items': []}
        i = _ws(s, i + 1)
        if s[i] == ']':
            node['end'] = i + 1
            return node, i + 1
        while True:
            v, i = jparse(s, i)
            node['items'].append(v)
            i = _ws(s, i)
            if s[i] == ',':
                i += 1
                continue
            assert s[i] == ']', (i, s[i - 40:i + 40])
            node['end'] = i + 1
            return node, i + 1
    if c == '"':
        st = i
        v, i = _pstr(s, i)
        return {'k': 's', 'start': st, 'end': i, 'v': v}, i
    st = i
    while i < len(s) and (s[i].isdigit() or s[i] in '-+.eE'):
        i += 1
    if i == st:  # true / false / null
        while i < len(s) and s[i].isalpha():
            i += 1
        lit = s[st:i]
        val = {'true': True, 'false': False, 'null': None}.get(lit)
        assert lit in ('true', 'false', 'null'), (i - 20, s[i - 20:i + 20])
        return {'k': 'l', 'start': st, 'end': i, 'v': val}, i
    tok = s[st:i]
    return {'k': 'n', 'start': st, 'end': i,
            'v': (float(tok) if ('.' in tok or 'e' in tok.lower()) else int(tok))}, i


def _load_text(path=FRAMES_PATH):
    with open(path, 'r', encoding='utf-8', newline='') as fh:
        return fh.read()


# ---------------------------------------------------------------- 栅格化
def _raster(rects, probe):
    """把 rect 列表铺到 150x112 格上。probe=True 用 28x28 探测盒（engine is_free 口径），
    probe=False 只判「格中心被覆盖」（任务书 §3 的 V4-1 口径）。"""
    R = 14.0 if probe else 0.0
    out = set()
    for rx, ry, rw, rh in rects:
        if rw <= 0.0 or rh <= 0.0:
            continue
        x0, y0 = rx - R, ry - R
        x1, y1 = rx + rw + R, ry + rh + R
        gx0 = max(0, int(x0 // TILE))
        gy0 = max(0, int(y0 // TILE))
        gx1 = min(GW - 1, int((x1 - 1e-6) // TILE))
        gy1 = min(GH - 1, int((y1 - 1e-6) // TILE))
        for gy in range(gy0, gy1 + 1):
            py = gy * TILE + TILE / 2.0
            if probe:
                if not (py - R < ry + rh and ry < py + R):
                    continue
            for gx in range(gx0, gx1 + 1):
                px = gx * TILE + TILE / 2.0
                if probe:
                    if px - R < rx + rw and rx < px + R:
                        out.add((gx, gy))
                else:
                    if rx <= px < rx + rw and ry <= py < ry + rh:
                        out.add((gx, gy))
    return out


def cells_probe(sd_list, houses):
    """28x28 probe 口径：返回被这些形状压住的格（engine is_free 口径）。"""
    rects = []
    for sd in sd_list:
        rects.extend(DV.solid_rects_of_frame({'shapes': [sd]}, houses))
    return _raster(rects, True)


def _shape_rects(sd, require_solid=True):
    """单个 shape 的矩形列表（rect/circle/polygon）。require_solid=False 用于「路面/田块」这类
    solid:false 的形状也要占格的情形（路 polygon 是 solid:false，必须照样算）。"""
    st = sd.get('type')
    if require_solid and not sd.get('solid'):
        return []
    out = []
    if st == 'rect':
        r = sd['rect']
        out.append((float(r[0]), float(r[1]), float(r[2]), float(r[3])))
    elif st == 'circle':
        c, r = sd['center'], float(sd['radius'])
        out.append((c[0] - r, c[1] - r, 2 * r, 2 * r))
    elif st == 'polygon':
        if len(sd.get('points', [])) >= 3:
            out.extend(DV.polygon_rects(sd['points']))
    return out


def cells_center(sd_list, require_solid=True):
    """覆盖该格中心（任务书 §3 的 V4-1 口径）——只认 rect/polygon，不看 house。"""
    rects = []
    for sd in sd_list:
        rects.extend(_shape_rects(sd, require_solid))
    return _raster(rects, False)


def rect_cells(r):
    x, y, w, h = r
    x0, y0 = int(x // TILE), int(y // TILE)
    x1 = int((x + w - 1) // TILE)
    y1 = int((y + h - 1) // TILE)
    return {(gx, gy) for gy in range(y0, y1 + 1) for gx in range(x0, x1 + 1)}


def is_v4(sd):
    return str(sd.get('note', '')).startswith('v4')


# ---------------------------------------------------------------- 障碍并集
def build_world():
    doc = DV.load_frames()
    houses = DV.load_houses()
    frames = doc['frames']

    # 1) 既有实心（不含 dress）——所有帧并集，probe 口径
    old_solid = set()
    for f in frames:
        keep = [s for s in f.get('shapes', [])
                if str(s.get('label', '')) not in DROP_LABELS]
        old_solid |= cells_probe(keep, houses)

    # 2) 河（label 河）逐列/逐行范围，用来决定山体的起手行
    river = set()
    for f in frames:
        for s in f.get('shapes', []):
            if str(s.get('label', '')) == '河' and s.get('solid'):
                river |= cells_center([s])

    # 3) 道路格（road:true 或 label 含「路」），所有帧并集（solid:false，必须照样算）
    road = set()
    for f in frames:
        for s in f.get('shapes', []):
            if s.get('road') or '路' in str(s.get('label', '')):
                road |= cells_center([s], require_solid=False)

    # 4) 房屋 lot（整块 bbox，比墙格更保守）
    house_lot = set()
    for f in frames:
        for s in f.get('shapes', []):
            if s.get('type') == 'house' and s.get('id') in houses:
                h = houses[str(s['id'])]
                lot = h.get('lot', [0, 0, 0, 0])
                ox, oy = int(s.get('pos', [0, 0])[0]) // TILE, int(s.get('pos', [0, 0])[1]) // TILE
                for gy in range(oy, oy + int(lot[3]) + 1):
                    for gx in range(ox, ox + int(lot[2]) + 1):
                        house_lot.add((gx, gy))

    # 5) 热点（格 + 1 环）
    hot = set()
    for f in frames:
        for h in f.get('hotspots', []):
            p = h.get('pos') or h.get('at') or [0, 0]
            gx, gy = int(p[0]) // TILE, int(p[1]) // TILE
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    hot.add((gx + dx, gy + dy))

    # 6) NPC 站位（格 + 1 环）
    npc = set()
    with open(NPCS_PATH, 'rb') as fh:
        nd = json.loads(fh.read().decode('utf-8'))
    for n in nd.get('npcs', []):
        p = n.get('pos', [0, 0])
        gx, gy = int(p[0]) // TILE, int(p[1]) // TILE
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                npc.add((gx + dx, gy + dy))

    # 7) 农田格（允许压，只报告）
    field = set()
    for f in frames:
        for s in f.get('shapes', []):
            if (s.get('type') == 'rect' and str(s.get('label', '')) == ''
                    and not s.get('road') and s.get('solid') is False):
                field |= rect_cells(s['rect'])

    # 8) 历史跨帧差异格（probe 口径，全部形状）：盖住就会改动既有债数字
    ids, maps, _pairs, _tot = DV.analyse(doc, houses)
    debt = set()
    for a in ids:
        for b in ids:
            if a < b:
                debt |= set(DV.mismatch_cells(maps, a, b))
    debt |= {(gx, gy) for gx, gy in BASELINE_DEBT_CELLS}

    forbid = old_solid | road | house_lot | hot | npc | debt
    return {
        'doc': doc, 'houses': houses, 'frames': frames,
        'old_solid': old_solid, 'river': river, 'road': road,
        'house_lot': house_lot, 'hot': hot, 'npc': npc,
        'field': field, 'debt': debt, 'forbid': forbid,
    }


# ---------------------------------------------------------------- 山体
def _jogs(n, base, amp, rng):
    """每 5~9 格换一次 ±amp 的厚度（确定性）。"""
    out = []
    while len(out) < n:
        ln = rng.randint(5, 9)
        d = rng.choice([-amp, -1, 0, 0, 1, amp])
        out.extend([base + d] * ln)
    return out[:n]


def _runs(vals):
    """[(start_index, end_index)] 连续非 0 段。"""
    out = []
    i = 0
    n = len(vals)
    while i < n:
        if vals[i] <= 0:
            i += 1
            continue
        j = i
        while j + 1 < n and vals[j + 1] > 0:
            j += 1
        out.append((i, j))
        i = j + 1
    return out


def plan():
    w = build_world()
    forbid = w['forbid']
    river = w['river']
    rng = random.Random(SEED)

    # 山体起手行：河道实心最底行 + 1（不去碰河）
    river_bottom = max((gy for gx, gy in river if gx <= 25), default=10)
    river_bottom_e = max((gy for gx, gy in river if gx >= 124), default=10)
    wy0 = river_bottom + 1
    ey0 = river_bottom_e + 1

    # ---- 西带：每行最左障碍
    west_t = _jogs(GH - wy0, 12, 2, rng)
    west_e = []
    for k, gy in enumerate(range(wy0, GH)):
        blocked = [gx for gx in range(0, 30) if (gx, gy) in forbid]
        lim = min(blocked) if blocked else GW
        west_e.append(0 if lim <= 0 else min(west_t[k], lim))

    # ---- 东带：每行最右障碍
    east_t = _jogs(GH - ey0, 15, 2, rng)
    east_s = []
    for k, gy in enumerate(range(ey0, GH)):
        blocked = [gx for gx in range(GW - 30, GW) if (gx, gy) in forbid]
        lim = (max(blocked) + 1) if blocked else 0
        s = max(GW - east_t[k], lim)
        east_s.append(GW if s > GW - 1 else s)

    # ---- 南带：每列最下障碍
    south_t = _jogs(GW, 20, 2, rng)
    south_s = []
    for gx in range(GW):
        blocked = [gy for gy in range(GH - 30, GH) if (gx, gy) in forbid]
        lim = (max(blocked) + 1) if blocked else 0
        s = max(GH - south_t[gx], lim)
        south_s.append(GH if s > GH - 1 else s)

    polys = []

    def add_poly(side, cells, pts, name):
        polys.append({'side': side, 'cells': cells, 'pts': pts, 'name': name})

    # 西：rows 段
    for (i0, i1) in _runs(west_e):
        gy0, gy1 = wy0 + i0, wy0 + i1
        e = {gy0 + k: west_e[i0 + k] for k in range(i1 - i0 + 1)}
        pts = [(0, gy0 * TILE), (e[gy0] * TILE, gy0 * TILE)]
        for gy in range(gy0, gy1):
            y = (gy + 1) * TILE
            pts.append((e[gy] * TILE, y))
            if e[gy + 1] != e[gy]:
                pts.append((e[gy + 1] * TILE, y))
        pts.append((e[gy1] * TILE, (gy1 + 1) * TILE))
        pts.append((0, (gy1 + 1) * TILE))
        cells = {(gx, gy) for gy in range(gy0, gy1 + 1) for gx in range(0, e[gy])}
        add_poly('west', cells, pts, '山体-西')

    # 东：rows 段
    for (i0, i1) in _runs([GW - v for v in east_s]):
        gy0, gy1 = ey0 + i0, ey0 + i1
        s = {gy0 + k: east_s[i0 + k] for k in range(i1 - i0 + 1)}
        W = GW * TILE
        pts = [(W, gy0 * TILE), (s[gy0] * TILE, gy0 * TILE)]
        for gy in range(gy0, gy1):
            y = (gy + 1) * TILE
            pts.append((s[gy] * TILE, y))
            if s[gy + 1] != s[gy]:
                pts.append((s[gy + 1] * TILE, y))
        pts.append((s[gy1] * TILE, (gy1 + 1) * TILE))
        pts.append((W, (gy1 + 1) * TILE))
        cells = {(gx, gy) for gy in range(gy0, gy1 + 1) for gx in range(s[gy], GW)}
        add_poly('east', cells, pts, '山体-东')

    # 南：cols 段
    for (i0, i1) in _runs([GH - v for v in south_s]):
        gx0, gx1 = i0, i1
        s = {gx0 + k: south_s[i0 + k] for k in range(i1 - i0 + 1)}
        H = GH * TILE
        pts = [(gx0 * TILE, s[gx0] * TILE)]
        for gx in range(gx0, gx1):
            x = (gx + 1) * TILE
            pts.append(((gx + 1) * TILE, s[gx] * TILE))
            if s[gx + 1] != s[gx]:
                pts.append(((gx + 1) * TILE, s[gx + 1] * TILE))
        pts.append(((gx1 + 1) * TILE, s[gx1] * TILE))
        pts.append(((gx1 + 1) * TILE, H))
        pts.append((gx0 * TILE, H))
        cells = {(gx, gy) for gx in range(gx0, gx1 + 1) for gy in range(s[gx], GH)}
        add_poly('south', cells, pts, '山体-南')

    # ---- 自检：多边形栅格化 == 设计格集
    for p in polys:
        got = cells_center([{'type': 'polygon', 'points': p['pts'], 'solid': True}])
        if got != p['cells']:
            raise SystemExit('POLY_MISMATCH %s 设计=%d 实际=%d 差=%s'
                             % (p['name'], len(p['cells']), len(got),
                                sorted(got ^ p['cells'])[:8]))

    # ---- 装饰空房（手选，全部在 gy54..58 空带；避开 12 格历史差异列 25/50/81/106）
    cand = [
        ('空房1', 13, 54, 5, 5),
        ('空房2', 31, 54, 6, 5),
        ('空房3', 40, 54, 7, 5),
        ('空房4', 84, 54, 8, 4),
        ('空房5', 111, 54, 8, 5),
        ('空房6', 122, 54, 6, 5),
    ]
    wall_cells = set()
    for p in polys:
        wall_cells |= p['cells']
    houses_out = []
    used = set()
    for nm, gx, gy, ww, hh in cand:
        cells = {(x, y) for y in range(gy, gy + hh) for x in range(gx, gx + ww)}
        bad = cells & (w['forbid'] | wall_cells | used)
        if bad:
            raise SystemExit('HOUSE_BLOCKED %s %s' % (nm, sorted(bad)[:12]))
        used |= cells
        houses_out.append({'name': nm, 'rect': [gx * TILE, gy * TILE, ww * TILE, hh * TILE],
                           'gx': gx, 'gy': gy, 'w': ww, 'h': hh, 'cells': cells})

    return w, polys, houses_out


# ---------------------------------------------------------------- 文本写回
_IND = '        '


def _fmt_pts(pts):
    rows = []
    for i, p in enumerate(pts):
        rows.append('%s    [%d, %d]%s' % (_IND, p[0], p[1], ',' if i < len(pts) - 1 else ''))
    return '\n'.join(rows)


def _poly_text(p, sd_name):
    bbox = bbox_of(p['cells']) if 'cells' in p else None
    note = 'v4 厚边山体 · %s gx%d..%d gy%d..%d' % (sd_name, bbox[0], bbox[2], bbox[1], bbox[3])
    return ('{\n%s  "type": "polygon",\n%s  "points": [\n%s\n%s  ],\n'
            '%s  "solid": true,\n%s  "label": "崖",\n%s  "color": "#5d5346",\n'
            '%s  "note": "%s"\n%s}'
            % (_IND, _IND, _fmt_pts(p['pts']), _IND, _IND, _IND, _IND, _IND, note, _IND))


def _house_text(h):
    bbox = (h['gx'], h['gy'], h['gx'] + h['w'] - 1, h['gy'] + h['h'] - 1)
    note = 'v4 装饰空房 · %s gx%d..%d gy%d..%d' % (h['name'], bbox[0], bbox[2], bbox[1], bbox[3])
    r = h['rect']
    return ('{\n%s  "type": "rect",\n%s  "rect": [%d,%d,%d,%d],\n'
            '%s  "solid": true,\n%s  "label": "空房",\n%s  "color": "#6b5b4a",\n'
            '%s  "facing": "south",\n%s  "note": "%s"\n%s}'
            % (_IND, _IND, r[0], r[1], r[2], r[3], _IND, _IND, _IND, _IND, _IND, note, _IND))


def bbox_of(cells):
    xs = [c[0] for c in cells]
    ys = [c[1] for c in cells]
    return (min(xs), min(ys), max(xs), max(ys))


def write_frames(polys, houses_out):
    text = _load_text()
    n_before = len(text)
    NL = '\r\n' if '\r\n' in text[:4000] else '\n'
    print('  newline=%r' % NL)
    root, _ = jparse(text, 0)
    farr = root['items']['frames']
    edits = []
    new_texts = [_poly_text(p, p['name']) for p in polys]
    new_texts += [_house_text(h) for h in houses_out]
    if NL != '\n':
        new_texts = [t.replace('\n', NL) for t in new_texts]

    for fnode in farr['items']:
        snode = fnode['items']['shapes']
        elems = snode['items']
        # 自检：原样重建必须逐字节相同（确认缩进/分隔符假设成立）
        orig = text[snode['start'] + 1:snode['end'] - 1]
        sep = ',' + NL + _IND
        rebuilt = NL + _IND + sep.join(text[e['start']:e['end']] for e in elems) + NL + '      '
        if rebuilt != orig:
            raise SystemExit('FORMAT_GUESS_FAIL at %d\n%r\n%r' % (snode['start'], orig[:120], rebuilt[:120]))
        keep = []
        dropped = 0
        for e in elems:
            sd = _sd_of(text, e)
            lab = str(sd.get('label', ''))
            if lab in DROP_LABELS or is_v4(sd):
                dropped += 1
                continue
            keep.append(text[e['start']:e['end']])
        parts = keep + new_texts
        inner = NL + _IND + sep.join(parts) + NL + '      '
        edits.append((snode['start'] + 1, snode['end'] - 1, inner))
        print('  frame %-8s keep=%d drop=%d add=%d'
              % (fnode['items']['id']['v'], len(keep), dropped, len(new_texts)))

    for st, en, rep in sorted(edits, key=lambda t: -t[0]):
        text = text[:st] + rep + text[en:]
    with open(FRAMES_PATH, 'w', encoding='utf-8', newline='') as fh:
        fh.write(text)
    print('WROTE %s (%d bytes -> %d bytes)' % (FRAMES_PATH, n_before, len(text)))


def _sd_of(text, enode):
    """把定位器节点转成 python dict（只为了读 label/note）。"""
    if enode['k'] == 'o':
        return {k: _sd_of(text, v) for k, v in enode['items'].items()}
    if enode['k'] == 'a':
        return [_sd_of(text, v) for v in enode['items']]
    if enode['k'] == 's':
        return enode['v']
    return enode['v']


# ---------------------------------------------------------------- 门禁
def gates(polys, houses_out):
    w = build_world()
    doc = w['doc']
    houses = w['houses']
    frames = doc['frames']

    new_shapes = []
    for p in polys:
        new_shapes.append({'type': 'polygon', 'points': p['pts'], 'solid': True,
                           'label': '崖', 'note': 'v4 ' + p['name']})
    for h in houses_out:
        new_shapes.append({'type': 'rect', 'rect': h['rect'], 'solid': True,
                           'label': '空房', 'note': 'v4 ' + h['name']})

    new_cells = set()
    for sd in new_shapes:
        new_cells |= cells_center([sd])

    # V4-1 五帧一致：真实读文件，各帧新增形状覆盖格必须两两相同
    real = []
    for f in frames:
        got = cells_center([s for s in f['shapes'] if is_v4(s)])
        real.append(got)
    mism = 0
    for i in range(len(real)):
        for j in range(len(real)):
            mism += len(real[i] - real[j])
    print('== V4-1 五帧一致（label:崖/空房，格心口径）==')
    print('  V4_1_MISMATCH_DRESS=%d  （各帧覆盖格数 %s）'
          % (mism, [len(x) for x in real]))
    print()

    # V4-2
    hot_cells = set()
    for f in frames:
        for h in f.get('hotspots', []):
            p = h.get('pos') or h.get('at') or [0, 0]
            hot_cells.add((int(p[0]) // TILE, int(p[1]) // TILE))
    npc_cells = set()
    with open(NPCS_PATH, 'rb') as fh:
        nd = json.loads(fh.read().decode('utf-8'))
    for n in nd.get('npcs', []):
        p = n.get('pos', [0, 0])
        npc_cells.add((int(p[0]) // TILE, int(p[1]) // TILE))
    house_cells = set()
    for f in frames:
        for s in f.get('shapes', []):
            if s.get('type') == 'house' and s.get('id') in houses:
                house_cells |= cells_probe([s], houses)
    road_cells = set()
    for f in frames:
        for s in f.get('shapes', []):
            if s.get('road') or '路' in str(s.get('label', '')):
                road_cells |= cells_center([s], require_solid=False)

    print('== V4-2 不压内容（新增实心格 ∩ X）==')
    print('  V4_2_HOTSPOT=%d %s' % (len(new_cells & hot_cells), sorted(new_cells & hot_cells)[:8]))
    print('  V4_2_NPC=%d %s' % (len(new_cells & npc_cells), sorted(new_cells & npc_cells)[:8]))
    print('  V4_2_HOUSE=%d %s' % (len(new_cells & house_cells), sorted(new_cells & house_cells)[:8]))
    print('  V4_2_ROAD=%d %s' % (len(new_cells & road_cells), sorted(new_cells & road_cells)[:8]))
    print()

    # V4-3
    field = set()
    for f in frames:
        for s in f.get('shapes', []):
            if (s.get('type') == 'rect' and str(s.get('label', '')) == ''
                    and not s.get('road') and s.get('solid') is False):
                field |= rect_cells(s['rect'])
    ov = new_cells & field
    print('== V4-3 压田报告 ==')
    print('  V4_3_FIELD_OVERLAP=%d  (FIELD_CELLS=%d)' % (len(ov), len(field)))
    by = {}
    for gx, gy in ov:
        by.setdefault(gy // 10, []).append((gx, gy))
    for k in sorted(by):
        xs = [c[0] for c in by[k]]
        print('    gy%02d..%02d: %d 格 gx%d..%d' % (k * 10, k * 10 + 9, len(by[k]), min(xs), max(xs)))
    print()

    # V4-4 历史债（用既有工具口径，必须 = 64 / 6510）
    ids, maps, pairs, tot = DV.analyse(doc, houses)
    _, _, pairs_nh, tot_nh = DV.analyse(doc, houses, lambda s: s.get('type') != 'house')
    _, _, pairs_dr, tot_dr = DV.analyse(doc, houses, DV.is_dress_shape)
    print('== V4-4 历史遗留债（lab/_dress_verify.py 口径）==')
    print('  MISMATCH=%d   (改动前基线 6510)' % tot)
    print('  MISMATCH_NO_HOUSE=%d   (改动前基线 64)' % tot_nh)
    print('  MISMATCH_DRESS=%d' % tot_dr)
    for a, b, n in pairs_nh:
        if n:
            print('    PAIR %s -> %s=%d cells=%s' % (a, b, n, DV.mismatch_cells(
                DV.analyse(doc, houses, lambda s: s.get('type') != 'house')[1], a, b)[:8]))
    print()

    # 可玩区域
    free_a1 = sum(1 for row in maps[ids[0]] for v in row if v)
    print('== 可玩区域 ==')
    playable = {(gx, gy) for gy in range(GH) for gx in range(GW) if maps[ids[0]][gy][gx]}
    bb = bbox_of(playable)
    print('  新增实心格=%d  五帧可站格 a1=%d' % (len(new_cells), free_a1))
    print('  可站点 bbox: gx%d..%d gy%d..%d  面积=%d 格'
          % (bb[0], bb[2], bb[1], bb[3], len(playable)))
    print()

    # 山口
    print('== 山口（道路从边界出去的地方，无法封死）==')
    west_gap = [gy for gy in range(GH) if not any((gx, gy) in new_cells for gx in range(0, 12))]
    east_gap = [gy for gy in range(GH) if not any((gx, gy) in new_cells for gx in range(138, 150))]
    south_gap = [gx for gx in range(GW) if not any((gx, gy) in new_cells for gy in range(100, 112))]
    print('  西带空行: %s' % _span_text(west_gap))
    print('  东带空行: %s' % _span_text(east_gap))
    print('  南带空列: %s' % _span_text(south_gap))

    ok = (mism == 0 and not (new_cells & hot_cells) and not (new_cells & npc_cells)
          and not (new_cells & house_cells) and not (new_cells & road_cells)
          and tot_nh == 64)
    print()
    print('V4_ALL_OK=%s' % ok)
    return ok


def _span_text(xs):
    if not xs:
        return 'none'
    out = []
    st = xs[0]
    pv = xs[0]
    for x in xs[1:]:
        if x == pv + 1:
            pv = x
            continue
        out.append('%d..%d' % (st, pv) if pv > st else '%d' % st)
        st = pv = x
    out.append('%d..%d' % (st, pv) if pv > st else '%d' % st)
    return ','.join(out)


def main(argv):
    do_gen = '--gen' in argv
    w, polys, houses_out = plan()
    print('== PLAN ==')
    for p in polys:
        bb = bbox_of(p['cells'])
        print('  %s  %d 格  gx%d..%d gy%d..%d  pts=%d'
              % (p['name'], len(p['cells']), bb[0], bb[2], bb[1], bb[3], len(p['pts'])))
    for h in houses_out:
        print('  %s  %d 格  gx%d..%d gy%d..%d' % (h['name'], len(h['cells']),
                                                 h['gx'], h['gx'] + h['w'] - 1,
                                                 h['gy'], h['gy'] + h['h'] - 1))
    if do_gen:
        write_frames(polys, houses_out)
    return 0 if gates(polys, houses_out) else 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))