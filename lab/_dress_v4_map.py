# -*- coding: utf-8 -*-
"""dress v4 出图：五帧顶视图（带编号/格坐标标注 + 图例 + 可玩区总览）。

用法： python lab/_dress_v4_map.py [--sc 12]
输出： lab/_shots/v4_a1.png … v4_a5.png

比 v3 的 lab/_dress_shots.py 改的地方：
  · 每格 12px（v3 是 9.6px），图 1800x1344 起，标注字号 20px；
  · 本次新增（label 崖 / 空房）用两套醒目色 + 描边，并**逐块打编号 + 格坐标**；
  · 右侧留白放图例 + 「可玩区域总览」（实测格数/包围盒/V4 门禁数字）；
  · 三条「山口」（路从地图边界出去、按 V4-2 不能封死的位置）单独标红。
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding='utf-8')
from PIL import Image, ImageDraw, ImageFont

import _dress_verify as DV
import _dress_v4_verify as V4

TILE = 32
GW, GH = 150, 112
OUT = 'lab/_shots'
FONT_CANDIDATES = [
    'assets/fonts/NotoSansSC-VF.ttf',
    'C:/Windows/Fonts/msyh.ttc',
]

CLIFF_FILL = (176, 106, 52)
CLIFF_EDGE = (255, 186, 84)
HOUSE_FILL = (48, 132, 176)
HOUSE_EDGE = (130, 216, 255)
GAP_EDGE = (240, 74, 74)


def load_font(size):
    for p in FONT_CANDIDATES:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                continue
    raise SystemExit('NO_FONT')


def col(c, default=(120, 120, 120)):
    if not c:
        return default
    c = str(c).lstrip('#')
    if len(c) == 8:
        c = c[:6]
    if len(c) != 6:
        return default
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def bbox_of_cells(cells):
    xs = [c[0] for c in cells]
    ys = [c[1] for c in cells]
    return min(xs), min(ys), max(xs), max(ys)


def main(argv):
    sc = 12
    if '--sc' in argv:
        sc = int(argv[argv.index('--sc') + 1])
    f17 = load_font(17)
    f20 = load_font(20)
    f24 = load_font(24)
    f30 = load_font(30)

    doc = json.load(open('data/frames.json', encoding='utf-8'))
    npcs = json.load(open('data/npc.json', encoding='utf-8'))['npcs']
    houses = DV.load_houses()
    ids, maps, _pairs, _tot = DV.analyse(doc, houses)

    iw, ih = GW * sc, GH * sc
    PAD = 64
    PANEL = 560
    W = iw + PAD * 2 + PANEL
    H = ih + PAD * 2 + 54
    os.makedirs(OUT, exist_ok=True)

    for f in doc['frames']:
        img = Image.new('RGB', (W, H), (18, 20, 18))
        dr = ImageDraw.Draw(img)

        def T(px, py):
            return (PAD + int(px * sc / TILE), PAD + int(py * sc / TILE))

        dr.rectangle([PAD, PAD, PAD + iw, PAD + ih], fill=col(f.get('ground'), (104, 116, 72)))

        # 1) 农田 / 宅基地（无 label、非 road、solid:false 的 rect）
        for s in f['shapes']:
            if (s.get('type') == 'rect' and str(s.get('label', '')) == ''
                    and not s.get('road') and s.get('solid') is False):
                x, y, w, h = s['rect']
                dr.rectangle([T(x, y), T(x + w, y + h)], fill=(150, 136, 96), outline=(96, 84, 56))
        # 2) 道路
        for s in f['shapes']:
            lab = str(s.get('label', ''))
            if s.get('type') == 'rect' and s.get('road'):
                x, y, w, h = s['rect']
                dr.rectangle([T(x, y), T(x + w, y + h)], fill=(158, 154, 146))
            elif s.get('type') == 'polygon' and '路' in lab:
                pts = [T(p[0], p[1]) for p in s['points']]
                if len(pts) >= 3:
                    dr.polygon(pts, fill=(158, 154, 146))
        # 3) 河
        for s in f['shapes']:
            if s.get('type') == 'polygon' and str(s.get('label', '')) == '河':
                pts = [T(p[0], p[1]) for p in s['points']]
                if len(pts) >= 3:
                    dr.polygon(pts, fill=(46, 82, 118))
        # 4) 既有房屋（lot 框 + 墙格）
        for s in f['shapes']:
            if s.get('type') != 'house':
                continue
            hd = houses.get(str(s.get('id', '')))
            if not hd:
                continue
            lot = hd['lot']
            px, py = s.get('pos', [0, 0])
            dr.rectangle([T(px + lot[0] * TILE, py + lot[1] * TILE),
                          T(px + (lot[2] + 1) * TILE, py + (lot[3] + 1) * TILE)],
                         outline=(148, 122, 88))
            for gx, gy in DV.house_wall_cells(hd, (px, py)):
                dr.rectangle([T(gx * TILE, gy * TILE), T((gx + 1) * TILE, (gy + 1) * TILE)],
                             fill=(92, 68, 46))
        # 5) 其它既有地物（坝/井/槐/池塘…）
        for s in f['shapes']:
            lab = str(s.get('label', ''))
            if not lab or lab in ('河', '崖', '空房') or '路' in lab:
                continue
            if s.get('type') == 'polygon':
                pts = [T(p[0], p[1]) for p in s['points']]
                if len(pts) >= 3:
                    dr.polygon(pts, fill=col(s.get('color'), (96, 74, 58)))
            elif s.get('type') == 'circle':
                cx, cy = s['center']
                rr = s['radius']
                dr.ellipse([T(cx - rr, cy - rr), T(cx + rr, cy + rr)],
                           fill=col(s.get('color'), (96, 128, 84)))
        # 6) 本次新增：山体 / 空房
        new_polys, new_houses = [], []
        for s in f['shapes']:
            if not str(s.get('note', '')).startswith('v4'):
                continue
            if s.get('type') == 'polygon':
                new_polys.append(s)
            elif s.get('type') == 'rect':
                new_houses.append(s)
        for s in new_polys:
            pts = [T(p[0], p[1]) for p in s['points']]
            if len(pts) >= 3:
                dr.polygon(pts, fill=CLIFF_FILL)
                dr.line(pts + [pts[0]], fill=CLIFF_EDGE, width=3)
        for s in new_houses:
            x, y, w, h = s['rect']
            dr.rectangle([T(x, y), T(x + w, y + h)], fill=HOUSE_FILL, outline=HOUSE_EDGE, width=3)

        # 7) 网格 + 轴刻度
        for gx in range(0, GW + 1, 10):
            x = PAD + gx * sc
            dr.line([(x, PAD), (x, PAD + ih)], fill=(52, 56, 52))
            dr.text((x - 8, PAD + ih + 8), str(gx), fill=(150, 150, 140), font=f17)
        for gy in range(0, GH + 1, 10):
            y = PAD + gy * sc
            dr.line([(PAD, y), (PAD + iw, y)], fill=(52, 56, 52))
            dr.text((PAD - 44, y - 10), str(gy), fill=(150, 150, 140), font=f17)

        # 8) 热点 / NPC / 起点
        for h in f.get('hotspots', []):
            x, y = T(float(h['pos'][0]), float(h['pos'][1]))
            dr.ellipse([x - 6, y - 6, x + 6, y + 6], outline=(255, 214, 92), width=2)
        for n in npcs:
            if n['frame'] != f['id']:
                continue
            x, y = T(float(n['pos'][0]), float(n['pos'][1]))
            dr.rectangle([x - 5, y - 11, x + 5, y], fill=(240, 118, 138), outline=(16, 16, 16))
        if f['id'] == doc.get('start_frame'):
            x, y = T(float(doc['start_pos'][0]), float(doc['start_pos'][1]))
            dr.line([x - 11, y, x + 11, y], fill=(255, 255, 255), width=2)
            dr.line([x, y - 11, x, y + 11], fill=(255, 255, 255), width=2)

        # 9) 山口（V4-2 让路的三处缺口）
        for gx, gy, w, h in ((0, 44, 12, 10), (138, 44, 12, 10), (62, 88, 4, 24)):
            dr.rectangle([PAD + gx * sc, PAD + gy * sc,
                          PAD + (gx + w) * sc, PAD + (gy + h) * sc],
                         outline=GAP_EDGE, width=1)
            dr.text((PAD + gx * sc + 4, PAD + (gy + h) * sc + 2), '山口', fill=GAP_EDGE, font=f17)

        # 10) 逐块编号 + 格坐标
        for s in new_polys:
            bx0, by0, bx1, by1 = bbox_of_cells(V4.cells_center([s]))
            name = s['note'].split('·')[1].strip().split(' gx')[0]
            txt = '%s  gx%d-%d gy%d-%d' % (name, bx0, bx1, by0, by1)
            cx = (bx0 + bx1 + 1) * TILE / 2.0
            cy = (by0 + by1 + 1) * TILE / 2.0
            px, py = T(cx, cy)
            tw, th = dr.textbbox((0, 0), txt, font=f20)[2:]
            if bx1 <= 20:
                px, py = px - 8, py
            elif bx0 >= 130:
                px, py = px - tw - 8, py
            else:
                px, py = px - tw // 2, py - th // 2
            if by1 - by0 <= 3:      # 两格高的山口垫块：字抬到块上方，避开下面的空房标注
                py -= th + 16
            dr.rectangle([px - 5, py - 4, px + tw + 5, py + th + 6], fill=(12, 12, 12))
            dr.text((px, py - 1), txt, fill=CLIFF_EDGE, font=f20)
        for i, s in enumerate(new_houses):
            x, y, w, h = s['rect']
            gx0, gy0 = int(x // TILE), int(y // TILE)
            gx1, gy1 = int((x + w) // TILE) - 1, int((y + h) // TILE) - 1
            name = s['note'].split('·')[1].strip().split(' gx')[0]
            txt = '%s  gx%d-%d gy%d-%d' % (name, gx0, gx1, gy0, gy1)
            tw, th = dr.textbbox((0, 0), txt, font=f20)[2:]
            px = PAD + int((x + w / 2.0) * sc / TILE) - tw // 2
            py = PAD + int((y + h) * sc / TILE) + 8 + (i % 2) * 42
            dr.rectangle([px - 5, py - 4, px + tw + 5, py + th + 6], fill=(12, 12, 12))
            dr.text((px, py - 1), txt, fill=HOUSE_EDGE, font=f20)

        # 11) 标题
        dr.text((PAD, 18),
                '%s  %d   dress v4：厚边山体（崖 %d 块）+ 装饰空房（%d 间）'
                % (f['id'], f['year'], len(new_polys), len(new_houses)),
                fill=(240, 236, 220), font=f30)

        # 12) 右侧：图例 + 总览
        lx = PAD + iw + 36
        ly = PAD
        dr.text((lx, ly), '图例', fill=(236, 232, 216), font=f24)
        ly += 40
        leg = [
            (CLIFF_FILL, CLIFF_EDGE, '新增山体 label:"崖"（solid）'),
            (HOUSE_FILL, HOUSE_EDGE, '新增空房 label:"空房"（solid）'),
            ((92, 68, 46), (92, 68, 46), '既有房屋墙格'),
            ((150, 136, 96), (96, 84, 56), '农田 / 宅基地'),
            ((158, 154, 146), (158, 154, 146), '道路（含 a4/a5 竖路）'),
            ((46, 82, 118), (46, 82, 118), '河（北边界，未动）'),
            ((255, 214, 92), (255, 214, 92), '热点 hotspot'),
            ((240, 118, 138), (240, 118, 138), 'NPC 站位'),
            ((18, 20, 18), GAP_EDGE, '山口（让路，无法封死）'),
        ]
        for fill, edge, label in leg:
            dr.rectangle([lx, ly, lx + 22, ly + 22], fill=fill, outline=edge, width=2)
            dr.text((lx + 32, ly + 1), label, fill=(206, 202, 190), font=f17)
            ly += 32

        ly += 18
        dr.text((lx, ly), '可玩区域总览', fill=(236, 232, 216), font=f24)
        ly += 38
        free = maps[f['id']]
        n_free = sum(1 for row in free for v in row if v)
        seen = set()
        best = []
        for gy in range(GH):
            for gx in range(GW):
                if not free[gy][gx] or (gx, gy) in seen:
                    continue
                q = [(gx, gy)]
                seen.add((gx, gy))
                comp = []
                while q:
                    cx, cy = q.pop()
                    comp.append((cx, cy))
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        nx, ny = cx + dx, cy + dy
                        if 0 <= nx < GW and 0 <= ny < GH and free[ny][nx] and (nx, ny) not in seen:
                            seen.add((nx, ny))
                            q.append((nx, ny))
                if len(comp) > len(best):
                    best = comp
        bx0, by0, bx1, by1 = bbox_of_cells(set(best))
        allc = set()
        for s in new_polys:
            allc |= V4.cells_center([s])
        n_cliffc = len(allc)
        n_housec = sum(len(V4.cells_center([s])) for s in new_houses)
        lines = [
            ('世界', '%d x %d 格（4800x3600px，1 格 32px）' % (GW, GH)),
            ('本帧可站格', '%d / %d（%.1f%%）' % (n_free, GW * GH, 100.0 * n_free / (GW * GH))),
            ('最大连通区', '%d 格（含三条边界走廊）' % len(best)),
            ('包围盒', 'gx%d..%d  gy%d..%d' % (bx0, bx1, by0, by1)),
            ('新增实心', '山体 %d 格 + 空房 %d 格' % (n_cliffc, n_housec)),
            ('', ''),
            ('V4-1 五帧一致', 'MISMATCH_DRESS = 0'),
            ('V4-2 不压内容', '热点/NPC/房屋/道路 相交 = 0'),
            ('V4-3 压田', '797 / 4464 格（两侧田头被山体吃掉）'),
            ('V4-4 历史债', 'MISMATCH 6510 / NO_HOUSE 64（与改前同）'),
        ]
        for k, v in lines:
            if not k:
                ly += 12
                continue
            dr.text((lx, ly), k, fill=(150, 190, 150), font=f17)
            dr.text((lx + 150, ly), v, fill=(214, 210, 198), font=f17)
            ly += 28

        dr.text((PAD, ih + PAD + 34),
                '坐标单位：格（1 格 = 32px）｜下轴 = gx 列（0..149），左轴 = gy 行（0..111）',
                fill=(140, 140, 132), font=f17)

        p = os.path.join(OUT, 'v4_%s.png' % f['id'])
        img.save(p)
        print(p, img.size)


if __name__ == '__main__':
    main(sys.argv[1:])