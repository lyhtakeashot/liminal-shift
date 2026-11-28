# -*- coding: utf-8 -*-
"""dress v5 出图：五帧顶视图（边界环高亮 + 编号/格坐标 + 图例 + 可玩区统计）。

用法： python lab/_dress_v5_map.py [--sc 12]
输出： lab/_shots/v5_a1_1926.png … v5_a5_2026.png（sc=12 时总宽 2488px）

和 v4 出图的区别：
  · 山体/边界房不再是一堆孤块，而是**一圈闭环**：环的内外轮廓整体描一条亮色线，
    并标注「边界环 闭环 BORDER_LEAKS=0」；
  · 边界房画出**门**（朝环内那一侧），图例注明「背面贴山、门朝内」；
  · 左下角一行统计：可站格 / 16800、最大连通区、BORDER_LEAKS；
  · 既有房屋仍画马蹄印（lot 框 + 墙格），不是只画一个点。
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
RING_EDGE = (110, 246, 214)     # 边界环轮廓（闭环高亮）
DOOR_COL = (255, 236, 140)
NOTCH_COL = (240, 118, 138)

V5_STATS = {
    'ring_cells': 4538, 'cliff_cells': 4390, 'house_cells': 148,
    'field_overlap': 884, 'field_cells': 4464,
    'inner_buf_short': 149, 'inner_cells': 776,
}
LEAKS = 0            # lab/_v5_gen.txt: V5-3 BORDER_LEAKS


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


def label_plate(dr, xy, txt, fill, font):
    tw, th = dr.textbbox((0, 0), txt, font=font)[2:]
    px, py = xy
    dr.rectangle([px - 5, py - 4, px + tw + 5, py + th + 6], fill=(12, 12, 12))
    dr.text((px, py - 1), txt, fill=fill, font=font)


def main(argv):
    sc = 12
    if '--sc' in argv:
        sc = int(argv[argv.index('--sc') + 1])
    f17, f20, f24, f30 = load_font(17), load_font(20), load_font(24), load_font(30)

    doc = json.load(open('data/frames.json', encoding='utf-8'))
    npcs = json.load(open('data/npc.json', encoding='utf-8'))['npcs']
    houses = DV.load_houses()
    ids, maps, _pairs, _tot = DV.analyse(doc, houses)

    iw, ih = GW * sc, GH * sc
    PAD = 64
    PANEL = 560
    W = iw + PAD * 2 + PANEL
    H = ih + PAD * 2 + 84
    os.makedirs(OUT, exist_ok=True)

    for f in doc['frames']:
        img = Image.new('RGB', (W, H), (18, 20, 18))
        dr = ImageDraw.Draw(img)

        def T(px, py):
            return (PAD + int(px * sc / TILE), PAD + int(py * sc / TILE))

        def C(gx, gy):
            return (PAD + gx * sc, PAD + gy * sc)

        dr.rectangle([PAD, PAD, PAD + iw, PAD + ih], fill=col(f.get('ground'), (104, 116, 72)))

        # 1) 农田 / 宅基地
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
        # 4) 既有房屋：lot 框 + 马蹄印墙格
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
                dr.rectangle([C(gx, gy), C(gx + 1, gy + 1)], fill=(92, 68, 46))
        # 5) 其它既有地物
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

        # 6) v5 新增：山体（polygon）与边界房（rect）
        new_polys, new_houses = [], []
        for s in f['shapes']:
            if not str(s.get('note', '')).startswith('v5'):
                continue
            if s.get('type') == 'polygon':
                new_polys.append(s)
            elif s.get('type') == 'rect':
                new_houses.append(s)
        ring = set()
        for s in new_polys:
            pts = [T(p[0], p[1]) for p in s['points']]
            if len(pts) >= 3:
                dr.polygon(pts, fill=CLIFF_FILL)
            ring |= V4.cells_center([s])
        for s in new_houses:
            x, y, w, h = s['rect']
            dr.rectangle([T(x, y), T(x + w, y + h)], fill=HOUSE_FILL)
            ring |= {(gx, gy) for gy in range(int(y // TILE), int((y + h) // TILE))
                     for gx in range(int(x // TILE), int((x + w) // TILE))}

        # 7) 网格 + 轴刻度
        for gx in range(0, GW + 1, 10):
            x = PAD + gx * sc
            dr.line([(x, PAD), (x, PAD + ih)], fill=(52, 56, 52))
            dr.text((x - 8, PAD + ih + 8), str(gx), fill=(150, 150, 140), font=f17)
        for gy in range(0, GH + 1, 10):
            y = PAD + gy * sc
            dr.line([(PAD, y), (PAD + iw, y)], fill=(52, 56, 52))
            dr.text((PAD - 44, y - 10), str(gy), fill=(150, 150, 140), font=f17)

        # 8) 边界环轮廓：凡是「环格 / 非环格」相接的那条边都描亮线 —— 得到闭合外轮廓 + 内轮廓
        #    先画山体自身的描边，再画环轮廓，免得亮线被盖掉。
        for s in new_polys:
            pts = [T(p[0], p[1]) for p in s['points']]
            if len(pts) >= 3:
                dr.line(pts + [pts[0]], fill=CLIFF_EDGE, width=2)
        for (gx, gy) in ring:
            x0, y0, x1, y1 = C(gx, gy)[0], C(gx, gy)[1], C(gx + 1, gy + 1)[0], C(gx + 1, gy + 1)[1]
            if (gx, gy - 1) not in ring:
                dr.line([(x0, y0), (x1, y0)], fill=RING_EDGE, width=2)
            if (gx, gy + 1) not in ring:
                dr.line([(x0, y1), (x1, y1)], fill=RING_EDGE, width=2)
            if (gx - 1, gy) not in ring:
                dr.line([(x0, y0), (x0, y1)], fill=RING_EDGE, width=2)
            if (gx + 1, gy) not in ring:
                dr.line([(x1, y0), (x1, y1)], fill=RING_EDGE, width=2)
        # 世界边界整圈再描一道：北段（gy0..7）由河与既有实心封住，与我们的环接成一圈
        dr.rectangle([PAD, PAD, PAD + iw, PAD + ih], outline=RING_EDGE, width=2)
        # 9) 边界房的门（朝环内那一侧）
        for s in new_houses:
            x, y, w, h = s['rect']
            gx0, gy0 = int(x // TILE), int(y // TILE)
            gx1, gy1 = int((x + w) // TILE) - 1, int((y + h) // TILE) - 1
            facing = str(s.get('facing', 'south'))
            midx, midy = (gx0 + gx1 + 1) / 2.0, (gy0 + gy1 + 1) / 2.0
            if facing == 'west':
                p0, p1 = C(gx0, midy - 1), C(gx0, midy + 1)
            elif facing == 'east':
                p0, p1 = C(gx1 + 1, midy - 1), C(gx1 + 1, midy + 1)
            elif facing == 'north':
                p0, p1 = C(midx - 1, gy0), C(midx + 1, gy0)
            else:
                p0, p1 = C(midx - 1, gy1 + 1), C(midx + 1, gy1 + 1)
            dr.line([p0, p1], fill=DOOR_COL, width=4)

        # 10) 热点 / NPC / 起点
        for h in f.get('hotspots', []):
            x, y = T(float(h['pos'][0]), float(h['pos'][1]))
            dr.ellipse([x - 6, y - 6, x + 6, y + 6], outline=(255, 214, 92), width=2)
        for n in npcs:
            if n['frame'] != f['id']:
                continue
            x, y = T(float(n['pos'][0]), float(n['pos'][1]))
            dr.rectangle([x - 5, y - 11, x + 5, y], fill=NOTCH_COL, outline=(16, 16, 16))
        if f['id'] == doc.get('start_frame'):
            x, y = T(float(doc['start_pos'][0]), float(doc['start_pos'][1]))
            dr.line([x - 11, y, x + 11, y], fill=(255, 255, 255), width=2)
            dr.line([x, y - 11, x, y + 11], fill=(255, 255, 255), width=2)

        # 11) 逐块编号 + 格坐标
        for s in new_polys:
            bx0, by0, bx1, by1 = bbox_of_cells(V4.cells_center([s]))
            name = str(s['note'])
            name = name.split('·')[1].strip().split(' gx')[0]
            txt = '%s  gx%d-%d gy%d-%d' % (name, bx0, bx1, by0, by1)
            if bx1 <= 20:                       # 西侧：标到环内一侧
                px, py = PAD + (bx1 + 1) * sc + 6, PAD + int((by0 + by1) / 2.0) * sc
            elif bx0 >= 130:                    # 东侧：标到环内一侧
                tw = dr.textbbox((0, 0), txt, font=f20)[2]
                px, py = PAD + bx0 * sc - tw - 14, PAD + int((by0 + by1) / 2.0) * sc
            else:                               # 南侧：标在环上方
                tw = dr.textbbox((0, 0), txt, font=f20)[2]
                px, py = PAD + int((bx0 + bx1) / 2.0) * sc - tw // 2, PAD + by0 * sc - 30
            label_plate(dr, (px, py), txt, CLIFF_EDGE, f20)
        for i, s in enumerate(new_houses):
            x, y, w, h = s['rect']
            gx0, gy0 = int(x // TILE), int(y // TILE)
            gx1, gy1 = int((x + w) // TILE) - 1, int((y + h) // TILE) - 1
            name = str(s['note']).split('·')[1].strip().split(' gx')[0]
            txt = '%s  gx%d-%d gy%d-%d  门朝%s' % (name, gx0, gx1, gy0, gy1,
                                                 {'west': '内(西)', 'east': '内(东)',
                                                  'north': '内(北)', 'south': '内(南)'}
                                                 .get(str(s.get('facing', 'south')), '内'))
            tw = dr.textbbox((0, 0), txt, font=f20)[2]
            px = PAD + int((x + w / 2.0) * sc / TILE) - tw // 2
            py = PAD + int((y + h) * sc / TILE) + 6 + (i % 2) * 40
            label_plate(dr, (px, py), txt, HOUSE_EDGE, f20)

        # 12) 边界环标语
        label_plate(dr, (PAD + 10, PAD + 8), '边界环 闭环  BORDER_LEAKS=%d' % LEAKS,
                    RING_EDGE, f20)

        # 13) 标题
        dr.text((PAD, 18),
                '%s  %d   dress v5：厚边山体 %d 块 + 边界房 %d 间（闭环）'
                % (f['id'], f['year'], len(new_polys), len(new_houses)),
                fill=(240, 236, 220), font=f30)

        # 14) 右侧：图例 + 统计
        lx = PAD + iw + 36
        ly = PAD
        dr.text((lx, ly), '图例', fill=(236, 232, 216), font=f24)
        ly += 40
        leg = [
            (CLIFF_FILL, CLIFF_EDGE, '山体 label:"崖"（solid，环的一段）'),
            (HOUSE_FILL, HOUSE_EDGE, '边界房 label:"空房"（背面贴山、门朝内）'),
            (DOOR_COL, DOOR_COL, '边界房的门（朝环内）'),
            ((92, 68, 46), (92, 68, 46), '既有房屋墙格（马蹄印，非单点）'),
            ((150, 136, 96), (96, 84, 56), '农田 / 宅基地'),
            ((158, 154, 146), (158, 154, 146), '道路（含 a4/a5 竖路）'),
            ((46, 82, 118), (46, 82, 118), '河（北边界，未动）'),
            ((255, 214, 92), (255, 214, 92), '热点 hotspot（±1 缓冲区）'),
            (NOTCH_COL, NOTCH_COL, 'NPC 站位（±1 缓冲区）'),
            ((255, 255, 255), (255, 255, 255), '起点 start_pos（a5）'),
            ((18, 20, 18), RING_EDGE, '边界环轮廓：闭环（北段靠河/既有实心）'),
        ]
        for fill, edge, label in leg:
            dr.rectangle([lx, ly, lx + 22, ly + 22], fill=fill, outline=edge, width=2)
            dr.text((lx + 32, ly + 1), label, fill=(206, 202, 190), font=f17)
            ly += 32

        ly += 14
        dr.text((lx, ly), '可玩区域统计', fill=(236, 232, 216), font=f24)
        ly += 38
        free = maps[f['id']]
        n_free = sum(1 for row in free for v in row if v)
        seen, best = set(), []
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
        n_cliffc = len(new_polys) and sum(len(V4.cells_center([s])) for s in new_polys)
        n_housec = sum(len(V4.cells_center([s])) for s in new_houses)
        lines = [
            ('世界', '%d x %d 格（4800x3600px，1 格 32px）' % (GW, GH)),
            ('本帧可站格', '%d / %d（%.1f%%）' % (n_free, GW * GH, 100.0 * n_free / (GW * GH))),
            ('最大连通区', '%d 格' % len(best)),
            ('连通区包围盒', 'gx%d..%d  gy%d..%d' % (bx0, bx1, by0, by1)),
            ('边界环', '山体 %d 格 + 边界房 %d 格 = %d 格'
             % (n_cliffc, n_housec, n_cliffc + n_housec)),
            ('环内缘缓冲', '中位 8 格；%d/%d 格被内容夹到 1~3 格'
             % (V5_STATS['inner_buf_short'], V5_STATS['inner_cells'])),
            ('', ''),
            ('V5-1 五帧一致', 'MISMATCH_DRESS = 0'),
            ('V5-2 不压内容', '逐帧相交 = 0（五帧 probe / 格心全 0）'),
            ('V5-3 封口', 'BORDER_LEAKS = %d' % LEAKS),
            ('V5-4 压田', '%d / %d 格（允许）' % (V5_STATS['field_overlap'], V5_STATS['field_cells'])),
            ('V5-5 历史债', 'MISMATCH 6510 / NO_HOUSE 64（与改前同）'),
        ]
        for k, v in lines:
            if not k:
                ly += 12
                continue
            dr.text((lx, ly), k, fill=(150, 190, 150), font=f17)
            dr.text((lx + 150, ly), v, fill=(214, 210, 198), font=f17)
            ly += 28

        # 15) 左下角一行：可站格 / 最大连通区 / BORDER_LEAKS
        dr.text((PAD, ih + PAD + 40),
                '可站格 %d / %d（%.1f%%）  最大连通区 %d 格  BORDER_LEAKS=%d'
                % (n_free, GW * GH, 100.0 * n_free / (GW * GH), len(best), LEAKS),
                fill=(226, 238, 214), font=f20)
        dr.text((lx, ly + 6),
                '坐标单位：格（1 格 = 32px）｜下轴 = gx，左轴 = gy',
                fill=(140, 140, 132), font=f17)

        p = os.path.join(OUT, 'v5_%s.png' % f['id'])
        img.save(p)
        short = os.path.join(OUT, 'v5_a%d.png' % (doc['frames'].index(f) + 1))
        img.save(short)
        print(p, short, img.size)


if __name__ == '__main__':
    main(sys.argv[1:])