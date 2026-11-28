# -*- coding: utf-8 -*-
"""v6 出图：五帧俯视图（每格 11px），标出
  · 边界环山体（西/东/南，照抄 frames.json 的 崖 polygon 实心格）
  · 东街连排 empty_e1/e2/e3（三间连续、门朝南、东端接东边界墙）
  · 既有房屋（马蹄印标法）
  · 每块新增区域编号 + 格坐标
  · 左下角 可站格 / 16800 + BORDER_LEAKS

输出 lab/_shots/v6_a1..a5.png。
用法: python lab/_v6_shots.py
"""
import json
import os
import sys
from collections import deque

from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'lab'))
import _dress_v4_verify as V4  # noqa: E402
import _dress_verify as DV  # noqa: E402
import _v6_ring as R  # noqa: E402

TILE, GW, GH = 32, 150, 112
SC = 11              # 每格像素 ≥10
PAD = 78
PANEL = 470
OUT = os.path.join(ROOT, 'lab', '_shots')

C_GROUND = (203, 191, 160)
C_ROAD = (216, 196, 138)
C_CLIFF = (93, 83, 70)
C_CLIFF_EDGE = (200, 158, 92)
C_ROW = (47, 127, 116)
C_ROW_EDGE = (127, 224, 207)
C_HOUSE = (48, 96, 140)
C_HOUSE_EDGE = (130, 200, 255)
C_OTHER = (107, 107, 96)
C_WATER = (64, 96, 116)
C_FIELD = (176, 160, 106)
C_TEXT = (240, 236, 220)
C_DIM = (176, 172, 160)
C_STAT = (226, 238, 214)
C_ACC = (255, 214, 120)

FONT_CANDIDATES = [
    os.path.join(ROOT, 'assets', 'fonts', 'NotoSansSC-VF.ttf'),
    'C:/Windows/Fonts/msyh.ttc',
]


def load_font(size):
    for p in FONT_CANDIDATES:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


FRAMES = json.load(open(os.path.join(ROOT, 'data', 'frames.json'), encoding='utf-8'))
HOUSES = {h['id']: h for h in json.load(
    open(os.path.join(ROOT, '_ref', 'houses', 'houses_data.json'), encoding='utf-8'))}
START = (int(FRAMES['start_pos'][0] // TILE), int(FRAMES['start_pos'][1] // TILE))
FORBID = R.forbid_of()   # 与生成器同一张禁入图

EDGE = {(x, y) for x in range(GW) for y in range(GH)
        if x <= 1 or x >= GW - 2 or y <= 1 or y >= GH - 2}


def cells_probe(sd):
    return set() if sd.get('solid') is not True else V4.cells_probe([sd], HOUSES)


def shapes_of(f):
    """-> cliff / water / other solid / road / field cells, {hid: wall cells}"""
    cliff, water, other, road, field = set(), set(), set(), set(), set()
    house_cells = {}
    for sd in f['shapes']:
        t = sd.get('type')
        lab = str(sd.get('label', ''))
        if t == 'house':
            hid = str(sd.get('id', ''))
            p = sd.get('pos', [0, 0])
            hd = HOUSES.get(hid)
            if hd is None:
                continue
            try:
                house_cells[hid] = set(DV.house_wall_cells(hd, (p[0], p[1])))
            except Exception:
                house_cells[hid] = set()
            continue
        if sd.get('solid') is True:
            if lab == '崖':
                cliff |= cells_probe(sd)
            elif lab == '河':
                water |= cells_probe(sd)
            else:
                other |= cells_probe(sd)
        else:
            cs = cells_center_of(sd)
            if bool(sd.get('road')) or lab in ('路', '岛'):
                road |= cs
            else:
                field |= cs
    return cliff, water, other, road, field, house_cells


def cells_center_of(sd):
    """非实心形状（路/田）：只画不挡路，用格心覆盖口径。"""
    try:
        return set(V4.cells_center([sd], require_solid=False))
    except Exception:
        return set()


def bfs_free(free, start):
    if start not in free:
        return set()
    seen = {start}
    q = deque([start])
    while q:
        x, y = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (x + dx, y + dy)
            if n in free and n not in seen:
                seen.add(n)
                q.append(n)
    return seen


def bbox(cells):
    xs = [c[0] for c in cells]
    ys = [c[1] for c in cells]
    return min(xs), min(ys), max(xs), max(ys)


def draw_frame(f, idx):
    cliff, water, other, road, field, house_cells = shapes_of(f)
    blocked = set(cliff) | set(water) | set(other)
    for c in house_cells.values():
        blocked |= c
    free = {(x, y) for x in range(GW) for y in range(GH)} - blocked
    reach = bfs_free(free, START)
    leaks = len(reach & EDGE)
    stand = len(free)
    row_cells = set()
    for hid in ('empty_e1', 'empty_e2', 'empty_e3'):
        row_cells |= house_cells.get(hid, set())
    old_houses = {k: v for k, v in house_cells.items() if not k.startswith('empty_e')}

    iw, ih = GW * SC, GH * SC
    W, H = PAD * 2 + iw + PANEL, PAD * 2 + ih + 96
    img = Image.new('RGB', (W, H), (26, 28, 26))
    dr = ImageDraw.Draw(img)
    f30, f22, f18, f15, f13 = (load_font(s) for s in (30, 22, 18, 15, 13))

    def X(gx):
        return PAD + gx * SC

    def Y(gy):
        return PAD + gy * SC

    dr.rectangle([PAD, PAD, PAD + iw, PAD + ih], fill=C_GROUND)

    # 田地（不挡路，先铺底层）
    for (gx, gy) in field:
        if 0 <= gx < GW and 0 <= gy < GH:
            dr.rectangle([X(gx), Y(gy), X(gx) + SC - 1, Y(gy) + SC - 1], fill=C_FIELD)

    # 路（不挡路，铺底层）
    for (gx, gy) in road:
        if 0 <= gx < GW and 0 <= gy < GH:
            dr.rectangle([X(gx), Y(gy), X(gx) + SC - 1, Y(gy) + SC - 1], fill=C_ROAD)

    # 河（实心，蓝灰）
    for (gx, gy) in water:
        dr.rectangle([X(gx), Y(gy), X(gx) + SC - 1, Y(gy) + SC - 1], fill=C_WATER)

    # 其它实心（坝 / 老井 / 路标 / 田埂）
    for (gx, gy) in other:
        dr.rectangle([X(gx), Y(gy), X(gx) + SC - 1, Y(gy) + SC - 1], fill=C_OTHER)

    # 既有房屋墙体（蓝）—— 内含马蹄印
    for hid, cs in old_houses.items():
        for (gx, gy) in cs:
            dr.rectangle([X(gx), Y(gy), X(gx) + SC - 1, Y(gy) + SC - 1], fill=C_HOUSE)
        if not cs:
            continue
        x0, y0, x1, y1 = bbox(cs)
        bx0, by0, bx1, by1 = X(x0), Y(y0), X(x1) + SC, Y(y1) + SC
        dr.rectangle([bx0, by0, bx1, by1], outline=C_HOUSE_EDGE, width=2)
        # 马蹄印：下半圆弧 + 两端短竖（U 口朝上）
        m = max(4, min(bx1 - bx0, by1 - by0) // 5)
        dr.arc([bx0 + m, by0 + m, bx1 - m, by1 - m], 0, 180,
               fill=C_HOUSE_EDGE, width=3)
        cx = (bx0 + bx1) // 2
        dr.line([cx - (bx1 - bx0) // 2 + m, by0 + m + 2,
                 cx - (bx1 - bx0) // 2 + m, (by0 + by1) // 2], fill=C_HOUSE_EDGE, width=3)
        dr.line([cx + (bx1 - bx0) // 2 - m, by0 + m + 2,
                 cx + (bx1 - bx0) // 2 - m, (by0 + by1) // 2], fill=C_HOUSE_EDGE, width=3)
        dr.text((bx0 + 2, by0 - 17), hid, fill=C_HOUSE_EDGE, font=f13)

    # 东街连排（青绿）+ 门朝南的门口刻度
    for hid in ('empty_e1', 'empty_e2', 'empty_e3'):
        cs = house_cells.get(hid, set())
        for (gx, gy) in cs:
            dr.rectangle([X(gx), Y(gy), X(gx) + SC - 1, Y(gy) + SC - 1], fill=C_ROW)
        if not cs:
            continue
        x0, y0, x1, y1 = bbox(cs)
        dr.rectangle([X(x0), Y(y0), X(x1) + SC, Y(y1) + SC], outline=C_ROW_EDGE, width=2)
        # 门朝南：南墙中段画一道亮色门槛
        mid = (x0 + x1) // 2
        dr.rectangle([X(mid) - SC // 2, Y(y1) + SC - 4, X(mid) + SC // 2, Y(y1) + SC + 1],
                     fill=C_ACC)
    # 连排东端接线（gx137..138 × gy40..44）：靠东边界山体那一列
    for gy in range(40, 45):
        dr.rectangle([X(137), Y(gy), X(138) + SC - 1, Y(gy) + SC - 1],
                     outline=C_ACC, width=1)

    # 山体（深褐）+ 内缘描边
    for (gx, gy) in cliff:
        dr.rectangle([X(gx), Y(gy), X(gx) + SC - 1, Y(gy) + SC - 1], fill=C_CLIFF)
    for (gx, gy) in cliff:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (gx + dx, gy + dy) not in cliff:
                if dx == 1:
                    dr.line([X(gx) + SC - 1, Y(gy), X(gx) + SC - 1, Y(gy) + SC - 1],
                            fill=C_CLIFF_EDGE, width=1)
                elif dx == -1:
                    dr.line([X(gx), Y(gy), X(gx), Y(gy) + SC - 1], fill=C_CLIFF_EDGE, width=1)
                elif dy == 1:
                    dr.line([X(gx), Y(gy) + SC - 1, X(gx) + SC - 1, Y(gy) + SC - 1],
                            fill=C_CLIFF_EDGE, width=1)
                else:
                    dr.line([X(gx), Y(gy), X(gx) + SC - 1, Y(gy)], fill=C_CLIFF_EDGE, width=1)

    # 10 格网格 + 坐标
    for gx in range(0, GW + 1, 10):
        dr.line([X(gx), PAD, X(gx), PAD + ih], fill=(52, 56, 52))
        dr.text((X(gx) - 8, PAD + ih + 8), str(gx), fill=C_DIM, font=f15)
    for gy in range(0, GH + 1, 10):
        dr.line([PAD, Y(gy), PAD + iw, Y(gy)], fill=(52, 56, 52))
        dr.text((PAD - 44, Y(gy) - 9), str(gy), fill=C_DIM, font=f15)

    # 起点
    sx, sy = START
    dr.ellipse([X(sx) + 1, Y(sy) + 1, X(sx) + SC - 2, Y(sy) + SC - 2],
               outline=(255, 120, 220), width=2)

    # ---- 新增区域编号 + 格坐标 ----
    # 直接复用生成器算出的 dw/de/ds 与 mountain，三片严格互不重叠
    dw, de, ds = (R.depths(FORBID, 'w'), R.depths(FORBID, 'e'), R.depths(FORBID, 's'))
    for y in range(R.CONN_Y0, R.CONN_Y1 + 1):
        de[y] = max(de[y], GW - R.CONN_X0)
    mountain = R.build_cells(dw, de, ds)
    south_set = {(x, y) for x in range(GW) for y in range(GH - ds[x], GH)}
    west_set = {(x, y) for y in range(GH) for x in range(dw[y])} - south_set
    east_set = {(x, y) for y in range(GH) for x in range(GW - de[y], GW)} - south_set - west_set
    assert west_set | east_set | south_set == mountain, 'region split broken'
    regions = []
    for name, cs, note in (
        ('① 西侧山体', west_set, '崖 polygon · 让出 shen lot+2 后止于 gx12'),
        ('② 东侧山体', east_set, '崖 polygon · gx137..138 处加厚接 e3 东墙'),
        ('③ 南侧山体', south_set, '崖 polygon · 让出 school lot+2 后止于 gy91'),
        ('④ 东街连排', row_cells, 'empty_e1/e2/e3 三间连续、门朝南'),
    ):
        if not cs:
            continue
        x0, y0, x1, y1 = bbox(cs)
        regions.append((name, (x0, y0, x1, y1), note))
        dr.rectangle([X(x0), Y(y0), X(x1) + SC, Y(y1) + SC],
                     outline=C_ACC if name.startswith('④') else C_CLIFF_EDGE, width=2)
        tag = '%s gx%d..%d gy%d..%d' % (name, x0, x1, y0, y1)
        tw = dr.textbbox((0, 0), tag, font=f18)[2]
        tx = min(max(X(x0) - 6, PAD + 4), PAD + iw - tw - 4)
        ty = max(Y(y0) - 26, PAD + 4)
        dr.rectangle([tx - 6, ty - 3, tx + tw + 6, ty + 22], fill=(20, 22, 20))
        dr.rectangle([tx - 6, ty - 3, tx + tw + 6, ty + 22], outline=C_ACC, width=1)
        dr.text((tx, ty), tag, fill=C_ACC, font=f18)
    regions.append(('⑤ 东端接线', (137, 40, 138, 44), '连排东端 ↔ 东边界墙'))

    # ---- 左下角统计 ----
    pct = 100.0 * stand / float(GW * GH)
    stat1 = '可站格 %d / %d (%.1f%%)  BORDER_LEAKS=%d' % (stand, GW * GH, pct, leaks)
    stat2 = '山体 %d 格 · 东街连排 %d 格 · 既有房屋 %d 栋 · 起手格 gx%d gy%d' % (
        len(cliff), len(row_cells), len(old_houses), START[0], START[1])
    bw = max(dr.textbbox((0, 0), stat1, font=f22)[2],
             dr.textbbox((0, 0), stat2, font=f18)[2]) + 32
    bx, by = PAD + 10, PAD + ih - 78
    dr.rectangle([bx, by, bx + bw, by + 68], fill=(18, 20, 18))
    dr.rectangle([bx, by, bx + bw, by + 68], outline=C_STAT, width=1)
    dr.text((bx + 14, by + 8), stat1, fill=C_STAT, font=f22)
    dr.text((bx + 14, by + 42), stat2, fill=C_DIM, font=f18)

    # ---- 标题 ----
    dr.text((PAD, 22), 'v6  %s   %d 年   整体右移 10 格（ΔX=+320）+ 边界环重建 + 东街连排'
            % (f['id'], int(f.get('year', 0))), fill=C_TEXT, font=f30)

    # ---- 右侧面板：图例 + 区域清单 ----
    lx = PAD + iw + 34
    ly = PAD
    dr.text((lx, ly), '图例', fill=C_TEXT, font=f22)
    ly += 40
    for col, lab in (
        (C_CLIFF, '边界环山体（崖 polygon，五帧同一格集）'),
        (C_ROW, '东街连排 empty_e1/e2/e3（实心建筑）'),
        (C_HOUSE, '既有房屋墙体（马蹄印＝lot 轮廓 + U 形）'),
        (C_OTHER, '其它实心：河 / 坝 / 老井 / 路标 / 田埂'),
        (C_ROAD, '道路 / 田地（road:true / solid:false，不挡路）'),
        (C_ACC, '编号标注与东端接线 10 格'),
        (C_WATER, '河（solid polygon，横贯全图）'),
        (C_FIELD, '田地 / 环岛内岛（solid:false）'),
    ):
        dr.rectangle([lx, ly + 2, lx + 22, ly + 20], fill=col)
        dr.rectangle([lx, ly + 2, lx + 22, ly + 20], outline=(80, 80, 74))
        dr.text((lx + 32, ly), lab, fill=(206, 202, 190), font=f15)
        ly += 30
    ly += 8
    dr.text((lx, ly), '新增区域（格坐标）', fill=C_TEXT, font=f22)
    ly += 40
    for name, bb, note in regions:
        dr.text((lx, ly), '%s  gx%d..%d  gy%d..%d' % (name, bb[0], bb[2], bb[1], bb[3]),
                fill=C_ACC, font=f18)
        ly += 26
        dr.text((lx + 14, ly), note, fill=C_DIM, font=f15)
        ly += 26
    ly += 10
    for line in (
        '东街连排：三间连续、门朝南、东端接东边界墙',
        '（e1 gx107..116 / e2 gx117..126 / e3 gx127..136，',
        '  户与户之间是共用实心墙列，无可穿行缝）',
        '',
        '山体让位口径: 房屋 lot 外扩 2 格 + 热点/NPC ±1 格',
        '             + 起手格，全部不吃；内部起伏 5~9 格一跳。',
        '五帧硬约束: 山体格集逐帧完全相同（MISMATCH_DRESS=0）。',
    ):
        dr.text((lx, ly), line, fill=C_DIM if line else C_DIM, font=f15)
        ly += 24

    dr.text((PAD, H - 34), '每格 %dpx ｜ 世界 4800×3600 ｜ 150×112 格' % SC,
            fill=(120, 120, 112), font=f15)

    p = os.path.join(OUT, 'v6_a%d.png' % idx)
    img.save(p)
    print('SHOT %s  可站格 %d/%d (%.1f%%)  leaks=%d  cliff=%d row=%d'
          % (p, stand, GW * GH, pct, leaks, len(cliff), len(row_cells)))
    return {'id': f['id'], 'stand': stand, 'pct': pct, 'leaks': leaks,
            'cliff': len(cliff), 'row': len(row_cells)}


def main():
    os.makedirs(OUT, exist_ok=True)
    rows = []
    for i, f in enumerate(FRAMES['frames']):
        rows.append(draw_frame(f, i + 1))
    print('---- 汇总 ----')
    for r in rows:
        print('%-9s 可站格 %d/16800 (%.1f%%)  BORDER_LEAKS=%d  cliff=%d row=%d'
              % (r['id'], r['stand'], r['pct'], r['leaks'], r['cliff'], r['row']))


if __name__ == '__main__':
    main()