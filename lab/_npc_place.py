# -*- coding: utf-8 -*-
"""N2 · NPC 站位求解器（确定性，无随机）。

v2（2026-11-27，按 lead 验收意见重做锚点）：
  站位不再只按「房前」排，先按**台词场景对应的地点**找位置，找不到才退回房前规则。

依据 docs/PROMPT-npc-exec.md §4.4 的过滤口径（一处都不放宽）：
  1. 与任意 solid:true 的 rect / polygon / circle 相交（半径 14 的圆）→ 丢；
     polygon 与 frame_data.gd 同口径：16px 扫描线切成矩形再判。
  2. 落在 road:true 的 rect 内、或落在 label 含「路」的 polygon 内 → 丢；（不挡主路）
     —— polygon 用 even-odd 点在多边形内判定（A4/A5 的环道是「路」多边形，可能是annulus）。
  3. 与任意 hotspot（与 FrameData.hotspots 同口径：frames.json 手写 + 房屋 clue 家具）距离 < 64 → 丢；
  4. 与已选点距离 < 96 → 丢；
  5. **站在老槐的树冠盒里 → 丢**（R1b 2026-11-27）：槐是 solid:false 的 circle，
     贴图按「底边对齐圆的底边、宽=直径」画（world_view._prop_box），深度按 sort_y =
     center.y + radius 排 ⇒ 落点 y 小于这条线的 NPC 会被树整个盖住（a5 的 w3/m3 正是如此）。
     所以把「label 含『槐』的 circle 的盒（center ± radius）外扩一圈人身半径」列为排除项 ——
     与 solid 无关（树不挡路，只挡视线），这是**站位可行性**约束，不是碰撞约束。

v2 的候选生成（字典序确定）：
  A. 锚点规则：以锚点格为中心，按 SCAN_RADII 由小到大、同一环按 (|dx|+|dy|, dy, dx) 排序扫格；
     第一个过全部过滤的给甲，同环下一个（与甲 ≥96）给乙。
     锚点来自 data/frames.json 自己的地标，不手拍坐标：
       ("hotspot", 关键词) —— 该帧 hotspots 里 label 含关键词那条的 pos；
       ("road_cross",)     —— 该帧全部 label 含「路」的多边形 bbox 的交集中心（十字路口）。
  B. 房前兜底（= v1 规则）：锚点 6..10 格内一个合法位都没有时，退回
     (hx + k*32, hy + 房屋高 + 32)，k ∈ {-3..3}，按 (房屋 id 字典序, k) 取。
     「房屋高」取 lot 的格高（lot=[x0,y0,x1,y1] 含两端）：(y1-y0+1)*32。

用法：
  python lab/_npc_place.py            # 只打印求解过程与站位表（不写盘）
  python lab/_npc_place.py --write    # 写 data/npc.json
  python lab/_npc_place.py --check    # 重算并与盘上的 data/npc.json 逐字节比；不一致 exit 1
  python lab/_npc_place.py --json     # 只打印结果 JSON（调试用）

本脚本不写 frames.json / houses_data.json，只读。
"""

import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRAMES_PATH = os.path.join(ROOT, "data", "frames.json")
HOUSES_PATH = os.path.join(ROOT, "_ref", "houses", "houses_data.json")
OUT_PATH = os.path.join(ROOT, "data", "npc.json")

TILE = 32.0
CHAR_RADIUS = 14.0      # §4.4 第 2 步
HOTSPOT_CLEAR = 64.0    # §4.4 第 4 步
NPC_GAP = 96.0          # §4.4 第 5 步
K_VALUES = [-3, -2, -1, 0, 1, 2, 3]
SCAN_RADII = [2, 3, 4, 5, 6, 8, 10]   # 锚点扫描半径（格）；>6 的环只在近处全被挡时才会用到

# 帧 ↔ 人物（§4.1 + 2026-11-27 总策划更正：按 docs/配音台词卡-豆包.md 场景表回推）
#   场景 1 a1_bang / 2 a2_well / 3 a3_field → W1 W2；场景 4 a2_field → M1 M2
#   ⇒ **1951 这一帧有两组人说话**（W1 W2 + M1 M2，共 4 人）。
FRAME_NPCS = {
    "a1_1926": ["w1", "w2"],
    "a2_1951": ["w1", "w2", "m1", "m2"],
    "a3_1976": ["w1", "w2"],
    "a4_2001": ["m1", "m2"],
    "a5_2026": ["w3", "m3"],
}
LEGAL_IDS = {"w1", "w2", "m1", "m2", "w3", "m3"}

# 台词场景锚点（docs/配音台词卡-豆包.md 的场景地点 → frames.json 里对应的地标）
# 键 = 帧 id，值 = [(人物组, 锚点描述)]，人物组按 FRAME_NPCS 的顺序切分。
# 组的先后 = 谁先拿环扫描里最先命中的格子（同环内 dx 升序 → 先西后东），facing 由
# facings_of 按 x 比较算出来，所以调换组序 = 调换两人各站哪一侧、朝向不变。
ANCHOR_PLAN = {
    "a1_1926": [(("w1", "w2"), ("hotspot", "坝"))],
    "a2_1951": [(("w1", "w2"), ("hotspot", "井")), (("m1", "m2"), ("hotspot", "田"))],
    "a3_1976": [(("w1", "w2"), ("hotspot", "田"))],
    "a4_2001": [(("m1", "m2"), ("hotspot", "超市"))],
    # a5 环岛岛心被 192px 老槐贴图占满，两人只能站树冠东西两侧：m3 西、w3 东
    # → 中点仍是岛心 (2048,1664)，旁听 zone 不用挪；m3 朝右、w3 朝左（面对面）。
    "a5_2026": [(("m3", "w3"), ("road_cross",))],
}


# ---------- 与 house_shape.gd 同口径：grid / 墙格 ----------

def grid_of(h):
    lot = h.get("lot", [0, 0, 0, 0])
    x0, y0, x1, y1 = int(lot[0]), int(lot[1]), int(lot[2]), int(lot[3])
    interior = set()
    for w in h.get("wings", []):
        wx, wy, ww, wh = int(w[0]), int(w[1]), int(w[2]), int(w[3])
        for j in range(wy + 1, wy + wh - 1):
            for i in range(wx + 1, wx + ww - 1):
                interior.add((i, j))

    def is_wall(i, j):
        if (i, j) in interior:
            return False
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (i + di, j + dj) in interior:
                return True
        return False

    part = set()
    for p in h.get("partitions", []):
        px1, py1, px2, py2 = int(p[0]), int(p[1]), int(p[2]), int(p[3])
        if px1 == px2:
            for j in range(min(py1, py2), max(py1, py2) + 1):
                part.add((px1, j))
        else:
            for i in range(min(px1, px2), max(px1, px2) + 1):
                part.add((i, py1))
    doors = {(int(d[0]), int(d[1])) for d in h.get("doors", [])}
    gates = {(int(g[0]), int(g[1])) for g in h.get("gate", [])}

    rows = []
    for j in range(y0, y1 + 1):
        row = ""
        for i in range(x0, x1 + 1):
            c = (i, j)
            if c in gates:
                row += "G"
            elif c in doors:
                row += "D"
            elif c in part or is_wall(i, j):
                row += "#"
            elif c in interior:
                row += "."
            else:
                row += " "
        rows.append(row)
    return rows, x0, y0


def wall_cells(h):
    """返回 [(cell_i, cell_j)]，绝对格坐标（与 house_shape.solid_rects 同口径）。"""
    rows, x0, y0 = grid_of(h)
    out = []
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch == "#":
                out.append((x0 + i, y0 + j))
    return out


def solid_walls(h, hx, hy):
    return [(hx + i * TILE, hy + j * TILE, TILE, TILE) for (i, j) in wall_cells(h)]


# ---------- frame_data.gd 同口径：polygon 扫描线 ----------

def polygon_scanlines(points, step=16.0):
    ys = [float(p[1]) for p in points]
    min_y, max_y = min(ys), max(ys)
    out = []
    y = math.floor(min_y / step) * step
    while y < max_y:
        xs = []
        n = len(points)
        for i in range(n):
            x1, y1 = float(points[i][0]), float(points[i][1])
            x2, y2 = float(points[(i + 1) % n][0]), float(points[(i + 1) % n][1])
            if (y1 <= y < y2) or (y2 <= y < y1):
                t = (y - y1) / (y2 - y1)
                xs.append(x1 + (x2 - x1) * t)
        xs.sort()
        i2 = 0
        while i2 + 1 < len(xs):
            xa, xb = xs[i2], xs[i2 + 1]
            if xb > xa:
                out.append((xa, y, xb - xa, step))
            i2 += 2
        y += step
    return out


def point_in_polygon(px, py, points):
    """even-odd 射线法：同一 polygon 里的外环 + 内环（annulus）也能正确判。"""
    inside = False
    n = len(points)
    j = n - 1
    for i in range(n):
        xi, yi = float(points[i][0]), float(points[i][1])
        xj, yj = float(points[j][0]), float(points[j][1])
        if (yi > py) != (yj > py):
            xint = (xj - xi) * (py - yi) / (yj - yi) + xi
            if px < xint:
                inside = not inside
        j = i
    return inside


def frame_solids(frame, houses):
    """与 FrameData.solid_rects 同口径的全部阻挡矩形。"""
    rects = []
    for s in frame.get("shapes", []):
        t = s.get("type", "")
        if t == "house":
            if bool(s.get("solid", False)):
                h = houses.get(s.get("id", ""))
                if h is None:
                    continue
                p = s.get("pos", [0, 0])
                rects.extend(solid_walls(h, float(p[0]), float(p[1])))
            continue
        if not bool(s.get("solid", False)):
            continue
        if t == "rect":
            r = s.get("rect", [0, 0, 0, 0])
            rects.append((float(r[0]), float(r[1]), float(r[2]), float(r[3])))
        elif t == "circle":
            c = s.get("center", [0, 0])
            rad = float(s.get("radius", 0))
            rects.append((float(c[0]) - rad, float(c[1]) - rad, rad * 2.0, rad * 2.0))
        elif t == "polygon":
            pts = s.get("points", [])
            if len(pts) >= 3:
                rects.extend(polygon_scanlines(pts))
    return rects


def frame_roads(frame):
    """(road_rects, road_polys)：road:true 的 rect + label 含「路」的 polygon。"""
    rects = []
    polys = []
    for s in frame.get("shapes", []):
        if s.get("type") == "rect" and bool(s.get("road", False)):
            r = s.get("rect", [0, 0, 0, 0])
            rects.append((float(r[0]), float(r[1]), float(r[2]), float(r[3])))
        elif s.get("type") == "polygon" and "路" in str(s.get("label", "")):
            pts = s.get("points", [])
            if len(pts) >= 3:
                polys.append([(float(p[0]), float(p[1])) for p in pts])
    return rects, polys


def frame_tree_boxes(frame):
    """label 含「槐」的 circle 的树冠盒（世界坐标 bbox），与 world_view._prop_box 同口径：
    底边对齐圆的底边、宽 = 直径 ⇒ 盒 = (cx-r, cy-r, 2r, 2r)。"""
    out = []
    for s in frame.get("shapes", []):
        if s.get("type", "") != "circle":
            continue
        if "槐" not in str(s.get("label", "")):
            continue
        c = s.get("center", [0, 0])
        rad = float(s.get("radius", 0))
        if rad <= 0.0:
            continue
        out.append((float(c[0]) - rad, float(c[1]) - rad, rad * 2.0, rad * 2.0))
    return out


def tree_blocks(x, y, box):
    """这个落点会被老槐挡吗？返回 ""（不挡）/ "tree"（绝不能站）/ "tree_side"（能站，但优先级低）。

    world_view._draw_prop 画树时贴图严格填满树冠盒（x ∈ [cx-r, cx+r]，y ∈ [cy-r, cy+r]），
    深度按 sort_y = cy + r（树干线）排。于是：
      · 盒内           → 整个人埋在树冠里（a5 的 w3/m3 原状）；
      · 盒北（同 x 段）→ 站在树后面，被树冠盖住，同样看不见人；
      · 盒南           → 树干线以南 ⇒ sort_y 大于树 ⇒ 画在树前面（要的）；
      · 盒东西两侧     → 与贴图不相交 ⇒ 看得见（只是前后关系排在树后，正确）。
    任务书 §3.3 的优先序就是「先树干南侧，其次东西两侧」，所以东西两侧标成低优先（由
    solve_group 的两轮扫描实现），盒内/盒北一律硬拒。

    判定只在树的影响范围（树冠盒外扩一格）内生效 —— 否则同一 x 段的整条南北走廊、
    乃至别的帧的地标都会被误伤（a2 的老井和 a2 的老槐同一个 x=2048，实测会被错杀）。
    """
    x0, y0, w, h = box
    pad = CHAR_RADIUS
    if not (x0 - TILE <= x <= x0 + w + TILE and y0 - TILE <= y <= y0 + h + TILE):
        return ""
    if x < x0 - pad or x > x0 + w + pad:
        return "tree_side"
    return "" if y >= y0 + h + pad else "tree"


def frame_hotspots(frame, houses, year):
    """与 FrameData.hotspots 同口径：frames.json 手写 + 房屋 clue 家具（reach 68）。"""
    out = []
    for hd in frame.get("hotspots", []):
        p = hd.get("pos", [0, 0])
        out.append((float(p[0]), float(p[1])))
    for s in frame.get("shapes", []):
        if s.get("type", "") != "house":
            continue
        h = houses.get(s.get("id", ""))
        if h is None:
            continue
        p = s.get("pos", [0, 0])
        hx, hy = float(p[0]), float(p[1])
        lot = h.get("lot", [0, 0, 0, 0])
        for f in h.get("furniture", []):
            if not bool(f.get("clue", False)):
                continue
            r = f.get("rect", [0, 0, 1, 1])
            if int(r[0]) < int(lot[0]) or int(r[1]) < int(lot[1]) \
                    or int(r[0]) + int(r[2]) - 1 > int(lot[2]) \
                    or int(r[1]) + int(r[3]) - 1 > int(lot[3]):
                continue
            cx = hx + (float(r[0]) + float(r[2]) * 0.5) * TILE
            cy = hy + (float(r[1]) + float(r[3]) * 0.5) * TILE
            out.append((cx, cy))
    return out


def circle_hits_rect(cx, cy, rect):
    x0, y0, w, hh = rect
    x1, y1 = x0 + w, y0 + hh
    nx = min(max(cx, x0), x1)
    ny = min(max(cy, y0), y1)
    dx, dy = cx - nx, cy - ny
    return dx * dx + dy * dy < CHAR_RADIUS * CHAR_RADIUS


def in_rect(px, py, rect):
    x0, y0, w, hh = rect
    return x0 <= px <= x0 + w and y0 <= py <= y0 + hh


def house_height(h):
    """「房屋高」= lot 格高（含两端）× TILE。"""
    lot = h.get("lot", [0, 0, 0, 0])
    return (int(lot[3]) - int(lot[1]) + 1) * TILE


# ---------- 锚点解析（全部来自 data/frames.json，不手拍坐标） ----------

def anchor_hotspot(frame, keyword):
    for hd in frame.get("hotspots", []):
        if keyword in str(hd.get("title", "")):
            p = hd.get("pos", [0, 0])
            return (float(p[0]), float(p[1])), "hotspot:%s" % keyword
    return None, None


def anchor_road_cross(frame):
    """路口锚点：优先用 label 含「岛」的多边形中心（环道中央的行人岛 = 十字路口正身），
    没有岛时退回全部「路」多边形 bbox 的交集中心。两者都取自 frames.json 自己的几何。"""
    for s in frame.get("shapes", []):
        if s.get("type") == "polygon" and "岛" in str(s.get("label", "")):
            pts = [(float(p[0]), float(p[1])) for p in s.get("points", [])]
            if len(pts) >= 3:
                x0 = min(p[0] for p in pts)
                x1 = max(p[0] for p in pts)
                y0 = min(p[1] for p in pts)
                y1 = max(p[1] for p in pts)
                return ((x0 + x1) * 0.5, (y0 + y1) * 0.5), "island"
    _, polys = frame_roads(frame)
    if not polys:
        return None, None
    x0 = max(min(p[0] for p in poly) for poly in polys)
    x1 = min(max(p[0] for p in poly) for poly in polys)
    y0 = max(min(p[1] for p in poly) for poly in polys)
    y1 = min(max(p[1] for p in poly) for poly in polys)
    if x1 <= x0 or y1 <= y0:
        return None, None
    return ((x0 + x1) * 0.5, (y0 + y1) * 0.5), "road_cross"


def resolve_anchor(frame, spec):
    kind = spec[0]
    if kind == "hotspot":
        return anchor_hotspot(frame, spec[1])
    if kind == "road_cross":
        return anchor_road_cross(frame)
    raise ValueError("unknown anchor spec: %r" % (spec,))


def ring_offsets(r):
    out = []
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if max(abs(dx), abs(dy)) != r:
                continue
            out.append((dx, dy))
    out.sort(key=lambda d: (abs(d[0]) + abs(d[1]), d[1], d[0]))
    return out


# ---------- 求解 ----------




def reject_reason(x, y, solids, road_rects, road_polys, hots, keep, trees):
    for r in solids:
        if circle_hits_rect(x, y, r):
            return "solid"
    for r in road_rects:
        if in_rect(x, y, r):
            return "road"
    for poly in road_polys:
        if point_in_polygon(x, y, poly):
            return "road"
    for r in trees:
        why = tree_blocks(x, y, r)
        if why:
            return why
    for hx, hy in hots:
        if (x - hx) ** 2 + (y - hy) ** 2 < HOTSPOT_CLEAR ** 2:
            return "hotspot"
    for p in keep:
        if (x - p["x"]) ** 2 + (y - p["y"]) ** 2 < NPC_GAP ** 2:
            return "near_npc"
    return ""


def house_front_candidates(frame, houses):
    cands = []
    for s in frame.get("shapes", []):
        if s.get("type", "") != "house":
            continue
        sid = str(s.get("id", ""))
        h = houses.get(sid)
        if h is None:
            continue
        p = s.get("pos", [0, 0])
        hx, hy = float(p[0]), float(p[1])
        base_y = hy + house_height(h) + TILE
        for k in K_VALUES:
            cands.append({"house": sid, "k": k, "x": hx + k * TILE, "y": base_y, "how": "house"})
    cands.sort(key=lambda c: (c["house"], c["k"]))
    return cands


def solve_group(frame, houses, spec, need, keep):
    """先锚点扫环，不足再退回房前规则；keep 是整帧共享的已选点（跨组也保持 ≥96）。"""
    solids = frame_solids(frame, houses)
    road_rects, road_polys = frame_roads(frame)
    trees = frame_tree_boxes(frame)
    hots = frame_hotspots(frame, houses, int(frame.get("year", 0)))

    detail = []
    picked = []
    anchor_px, anchor_src = resolve_anchor(frame, spec)

    if anchor_px is not None:
        acx = round(anchor_px[0] / TILE) * TILE
        acy = round(anchor_px[1] / TILE) * TILE
        for r in SCAN_RADII:
            ring = []
            for dx, dy in ring_offsets(r):
                x, y = acx + dx * TILE, acy + dy * TILE
                ring.append((x, y))
            for x, y in ring:
                if len(picked) >= need:
                    break
                reason = reject_reason(x, y, solids, road_rects, road_polys, hots, keep + picked, trees)
                detail.append(({"house": "anchor:%s" % anchor_src, "k": 0, "x": x, "y": y,
                                "how": "anchor", "r": r}, reason))
                if reason in ("", "tree_side"):
                    picked.append({"house": "anchor:%s" % anchor_src, "k": 0, "x": x, "y": y,
                                   "how": "anchor", "r": r})
            if len(picked) >= need:
                break

    # 不足 → 房前兜底（不放宽任何过滤）
    fallback = 0
    if len(picked) < need:
        for c in house_front_candidates(frame, houses):
            if len(picked) >= need:
                break
            reason = reject_reason(c["x"], c["y"], solids, road_rects, road_polys, hots, keep + picked, trees)
            detail.append((c, reason))
            if reason in ("", "tree_side"):
                picked.append({"house": c["house"], "k": c["k"], "x": c["x"], "y": c["y"],
                               "how": "house"})
                fallback += 1

    return picked, detail, anchor_px, anchor_src, fallback


def facings_of(pts):
    """两人一组相对而立：甲朝向指向乙的水平方向；同 x 取 left（确定性兜底），乙取反。"""
    out = []
    i = 0
    while i < len(pts):
        if i + 1 >= len(pts):
            out.append("left")
            i += 1
            continue
        a, b = pts[i], pts[i + 1]
        if b["x"] > a["x"]:
            fa = "right"
        elif b["x"] < a["x"]:
            fa = "left"
        else:
            fa = "left"
        out.append(fa)
        out.append("left" if fa == "right" else "right")
        i += 2
    return out


def build(argv):
    with open(FRAMES_PATH, encoding="utf-8") as f:
        frames_doc = json.load(f)
    with open(HOUSES_PATH, encoding="utf-8") as f:
        houses = {h["id"]: h for h in json.load(f)}

    frames = {f["id"]: f for f in frames_doc["frames"]}
    npcs = []
    table = []
    problems = []
    details = {}

    for fid, ids in FRAME_NPCS.items():
        frame = frames[fid]
        plan = ANCHOR_PLAN.get(fid, [])
        keep = []
        all_detail = []
        fb_total = 0
        for group, spec in plan:
            picked, detail, anchor_px, anchor_src, fb = solve_group(
                frame, houses, spec, len(group), keep)
            all_detail.extend(detail)
            keep.extend(picked)
            fb_total += fb
            fcg_list = facings_of(picked)
            for i, nid in enumerate(group[:len(picked)]):
                c = picked[i]
                pos = [int(c["x"]), int(c["y"])]
                assert pos[0] % 32 == 0 and pos[1] % 32 == 0, "坐标不是 32 的倍数：%s" % pos
                dist = None
                if anchor_px is not None:
                    dist = round(math.hypot(pos[0] - anchor_px[0], pos[1] - anchor_px[1]) / TILE, 2)
                npcs.append({"frame": fid, "id": nid, "pos": pos, "facing": fcg_list[i]})
                table.append({
                    "frame": fid, "id": nid, "pos": pos, "facing": fcg_list[i],
                    "grid": [pos[0] // 32, pos[1] // 32],
                    "anchor": anchor_src, "anchor_px": anchor_px,
                    "dist": dist, "how": c["how"], "house": c["house"], "k": c["k"],
                })
            if len(picked) < len(group):
                problems.append("%s 组 %s 需要 %d 个点，只解出 %d 个"
                                % (fid, "+".join(group), len(group), len(picked)))
        details[fid] = all_detail

    doc = {
        "_note": "NPC 站位表。frame 用 frames.json 的 frame id；pos 是脚底中心像素坐标"
                 "（与 player_pos 同口径）；facing 取 left/right。"
                 "坐标由 lab/_npc_place.py 按 PROMPT-npc-exec.md §4.4 确定性生成，勿手改。",
        "npcs": npcs,
    }
    return doc, table, problems, details, houses, frames


def render_json(doc):
    lines = ["{", '  "_note": %s,' % json.dumps(doc["_note"], ensure_ascii=False), '  "npcs": [']
    for i, n in enumerate(doc["npcs"]):
        comma = "," if i + 1 < len(doc["npcs"]) else ""
        lines.append("    " + json.dumps(n, ensure_ascii=False) + comma)
    lines.append("  ]")
    lines.append("}")
    return "\n".join(lines) + "\n"


def main(argv):
    doc, table, problems, details, houses, frames = build(argv)
    text = render_json(doc)
    out = []

    out.append("NPC_PLACE frames=%d npcs=%d problems=%d" % (len(FRAME_NPCS), len(doc["npcs"]), len(problems)))
    for p in problems:
        out.append("PROBLEM %s" % p)
    out.append("")
    out.append("%-9s %-3s %-13s %-10s %-6s %-5s %s" %
               ("frame", "id", "pos(px)", "pos(格)", "facing", "dist", "anchor / how"))
    for r in table:
        a = r["anchor"] or "-"
        ap = ("(%d,%d)" % (int(r["anchor_px"][0]), int(r["anchor_px"][1]))) if r["anchor_px"] else "-"
        out.append("%-9s %-3s %-13s %-10s %-6s %-5s %s %s %s" % (
            r["frame"], r["id"], str(tuple(r["pos"])), str(tuple(r["grid"])), r["facing"],
            ("%.2f" % r["dist"]) if r["dist"] is not None else "-",
            a, ap, r["how"] if r["how"] == "house" else ""))
    out.append("")
    out.append("-- 锚点环扫描明细（每帧前 16 条；DROP 原因 solid/road/hotspot/near_npc）--")
    for fid in FRAME_NPCS:
        for c, reason in details[fid][:16]:
            out.append("  %s %-18s r=%-2s pos=(%d,%d) %s" % (
                fid, c["house"], str(c.get("r", "-")), int(c["x"]), int(c["y"]),
                "KEEP" if not reason else "DROP:" + reason))

    # GBK 控制台：中文经 PowerShell 会乱码，统一写 UTF-8 文件再读
    with open(os.path.join(ROOT, "lab", "_out_npc_place.txt"), "w",
              encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out) + "\n")

    if "--json" in argv:
        sys.stdout.write(text)
        return 0

    if "--check" in argv:
        try:
            with open(OUT_PATH, encoding="utf-8") as f:
                cur = f.read()
        except OSError:
            print("NPC_PLACE_CHECK changed (missing %s)" % OUT_PATH)
            return 1
        if cur == text:
            print("NPC_PLACE_CHECK ok")
            return 0
        print("NPC_PLACE_CHECK changed")
        a = cur.splitlines()
        b = text.splitlines()
        shown = 0
        for i in range(max(len(a), len(b))):
            la = a[i] if i < len(a) else "<missing>"
            lb = b[i] if i < len(b) else "<missing>"
            if la != lb:
                print("  line %d\n    disk: %s\n    calc: %s" % (i + 1, la, lb))
                shown += 1
                if shown >= 5:
                    break
        return 1

    if "--write" in argv:
        with open(OUT_PATH, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        print("WROTE %s (%d bytes)" % (OUT_PATH, os.path.getsize(OUT_PATH)))
    else:
        print("DRY_RUN (加 --write 才写 data/npc.json；明细见 lab/_out_npc_place.txt)")

    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))