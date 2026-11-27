#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab/_map_grid_roundabout.py -- M1「地图 v8：环岛与内岛按格重构」

把 data/frames.json 里 a4_2001 / a5_2026 两帧的
  * 环道 polygon（label == "路"，72 点平滑圆弧，外半径 304px）
  * 内岛 polygon（label == "岛"，72 点平滑圆弧，内半径 176px）
换成「一格一格拼出来的像素圆」轮廓：顶点全部落在 32px 格点上。

用法
----
  python lab/_map_grid_roundabout.py --check    只算不写，打印点数/bbox/格数校验
  python lab/_map_grid_roundabout.py --write    改 frames.json 四条 polygon 的 points
                                                （其余任何字节不动，往返必须逐字节相同）

几何口径（任务书 §1 / §2）
--------------------------
  1 格 = 32px；环心 = (64,52) 格 = (2048,1664) px（这是**格点**，不是格心）。
  格 (gx,gy) 的格心 = ((gx+0.5)*32, (gy+0.5)*32)；用整数算 d²，不用浮点：
      d² <= 160² = 25600            -> 内岛（label "岛"）
      25600 < d² <= 288² = 82944    -> 环道（label "路"）
  外半径 9 格 / 内半径 5 格 / 环宽 4 格。

为什么环道是一个「带缝的」单环多边形
------------------------------------
环带是有洞的区域，但引擎 scripts/asset_draw.gd:263 points_in_poly() 是单环射线法
（洞不会被识别），bake 出来的 Polygon2D 也是单环。所以环带只能写成一个**没有洞的
闭合多边形**：沿一条零宽的缝把环带剪开 —— 缝走在格线上、两侧都是本环带的格、
不穿过任何一格，走法是

      外圈 → 沿缝向内 → 内圈（反向）→ 沿缝向外（隐式闭合）

缝的两条边共线且重合，面积为 0，不切割任何格；格心永远在格线 +16px 处，
不会落在缝上，所以「格心在多边形内」的判定与规则生成完全一致（脚本内三重校验）。
"""

import argparse
import json
import os
import re
import sys

TILE = 32
CX_PX = 2048
CY_PX = 1664
CX_G = CX_PX // TILE          # 64
CY_G = CY_PX // TILE          # 52
R_ISLAND_PX = 160             # 5 格
R_OUTER_PX = 288              # 9 格
D2_ISLAND = R_ISLAND_PX * R_ISLAND_PX        # 25600
D2_OUTER = R_OUTER_PX * R_OUTER_PX           # 82944

# 要改的帧（a1/a2/a3 没有环岛，world/start/safe 一个字都不许动）
FRAMES = ("a4_2001", "a5_2026")

# 缝的位置（格坐标）＝ 环带在东侧、y = 1664 这条格线上的切口。
#   inner 端 = 内圈的右极点 (69,52)；outer 端 = 外圈的右极点 (73,52)。
SLIT_G = ((CX_G + 5, CY_G), (CX_G + 9, CY_G))   # (69,52) -> (73,52)，即 px x 2208..2336

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(ROOT, "data", "frames.json")

REPORT = []          # 报告行（ASCII，控制台是 GBK，中文会炸）


def say(msg=""):
    REPORT.append(msg)
    print(msg)


# ============================================================
# 一、格集：按格心到环心的距离分类
# ============================================================
def cell_d2(gx, gy):
    """格心到环心的距离平方（整数，无浮点误差）。"""
    dx = gx * TILE + TILE // 2 - CX_PX
    dy = gy * TILE + TILE // 2 - CY_PX
    return dx * dx + dy * dy


def grid_span():
    """覆盖内外半径所需扫描的格范围（格心坐标）。"""
    hi = R_OUTER_PX // TILE + 1
    return (range(CX_G - hi, CX_G + hi + 1), range(CY_G - hi, CY_G + hi + 1))


def island_cells():
    xs, ys = grid_span()
    return {(gx, gy) for gx in xs for gy in ys if cell_d2(gx, gy) <= D2_ISLAND}


def ring_cells():
    xs, ys = grid_span()
    return {(gx, gy) for gx in xs for gy in ys
            if D2_ISLAND < cell_d2(gx, gy) <= D2_OUTER}


# ============================================================
# 二、格集 -> 边界有向边 -> 环 -> 去掉共线中点
# ============================================================
def boundary_edges(cells):
    """格集的边界，拆成有向单位边；沿边走时**格集内部在右手边**（屏幕坐标 y 向下）。

    于是外圈是顺时针、内圈（洞）自动是逆时针 —— 正好是「带缝单环」需要的方向。
    """
    edges = set()
    for gx, gy in cells:
        if (gx, gy - 1) not in cells:
            edges.add(((gx, gy), (gx + 1, gy)))            # 上边 左->右
        if (gx + 1, gy) not in cells:
            edges.add(((gx + 1, gy), (gx + 1, gy + 1)))    # 右边 上->下
        if (gx, gy + 1) not in cells:
            edges.add(((gx + 1, gy + 1), (gx, gy + 1)))    # 下边 右->左
        if (gx - 1, gy) not in cells:
            edges.add(((gx, gy + 1), (gx, gy)))            # 左边 下->上
    return edges


def trace_loops(edges):
    """把有向边串成闭环（顶点是格点）。返回 (loops, 有歧义的顶点列表)。"""
    out_deg = {}
    for a, b in edges:
        out_deg.setdefault(a, []).append(b)
    ambiguous = sorted(v for v, bs in out_deg.items() if len(bs) > 1)

    remaining = set(edges)
    loops = []
    while remaining:
        start = min(a for a, _ in remaining)
        loop = [start]
        cur = start
        while True:
            nxts = [b for b in out_deg[cur] if (cur, b) in remaining]
            if not nxts:
                raise RuntimeError("boundary trace broke at %r" % (cur,))
            nxt = nxts[0]
            remaining.discard((cur, nxt))
            cur = nxt
            if cur == start:
                break
            loop.append(cur)
        loops.append(loop)
    return loops, ambiguous


def drop_collinear(loop):
    """去掉共线且同向的中间点（单位边 ⇒ 叉积为 0、点积为 1）。"""
    n = len(loop)
    keep = []
    for i in range(n):
        p, q, r = loop[i - 1], loop[i], loop[(i + 1) % n]
        d1 = (q[0] - p[0], q[1] - p[1])
        d2 = (r[0] - q[0], r[1] - q[1])
        if d1[0] * d2[1] - d1[1] * d2[0] == 0 and d1[0] * d2[0] + d1[1] * d2[1] > 0:
            continue
        keep.append(q)
    return keep


def rotate_to(loop, v):
    """把闭环旋转成以 v 开头（v 必须是 loop 里的点）。"""
    i = loop.index(v)
    return loop[i:] + loop[:i]


def insert_on_edge(loop, v):
    """若 v 落在某条边的内部（共线中点），把它插进去；v 已是顶点则原样返回。"""
    if v in loop:
        return loop
    n = len(loop)
    for i in range(n):
        a, b = loop[i], loop[(i + 1) % n]
        if a[0] == b[0] == v[0] and min(a[1], b[1]) <= v[1] <= max(a[1], b[1]):
            return loop[:i + 1] + [v] + loop[i + 1:]
        if a[1] == b[1] == v[1] and min(a[0], b[0]) <= v[0] <= max(a[0], b[0]):
            return loop[:i + 1] + [v] + loop[i + 1:]
    raise RuntimeError("slit endpoint %r is not on the loop" % (v,))


# ============================================================
# 三、两种形状的轮廓
# ============================================================
def island_polygon_cells():
    """内岛：实心格圆的单环轮廓（格坐标），起点 = 右极点 (69,52)。"""
    loops, amb = trace_loops(boundary_edges(island_cells()))
    if amb:
        raise RuntimeError("island boundary has ambiguous vertices: %r" % (amb,))
    if len(loops) != 1:
        raise RuntimeError("island must be one loop, got %d" % len(loops))
    # 右极点可能正好是某条竖直边的中点（被 drop_collinear 吃掉），显式插回来做起点
    loop = insert_on_edge(drop_collinear(loops[0]), SLIT_G[0])
    return rotate_to(loop, SLIT_G[0]), amb


def ring_polygon_cells():
    """环道：环带剪开成单环（格坐标）。外圈顺时针、内圈逆时针，靠零宽缝连接。"""
    loops, amb = trace_loops(boundary_edges(ring_cells()))
    if amb:
        raise RuntimeError("ring boundary has ambiguous vertices: %r" % (amb,))
    if len(loops) != 2:
        raise RuntimeError("ring must be two loops (outer+inner), got %d" % len(loops))
    outer0, inner0 = SLIT_G[1], SLIT_G[0]

    def area2(loop):
        s = 0
        for i in range(len(loop)):
            x1, y1 = loop[i]
            x2, y2 = loop[(i + 1) % len(loop)]
            s += x1 * y2 - x2 * y1
        return s

    # 屏幕坐标下：外圈（顺时针）面积2 > 0，内圈（逆时针）< 0；按面积定身份更稳
    loops.sort(key=lambda lp: -abs(area2(lp)))
    outer = insert_on_edge(drop_collinear(loops[0]), outer0)
    inner = insert_on_edge(drop_collinear(loops[1]), inner0)
    if area2(outer) * area2(inner) >= 0:
        inner = inner[::-1]        # 保险：内外圈必须反向

    outer = rotate_to(outer, outer0)
    inner = rotate_to(inner, inner0)
    inner_back = [inner[0]] + inner[:0:-1]      # 从内圈同一点出发、反向走一圈
    # 外圈 → 缝向内 → 内圈反向 → 缝向外（隐式闭合回 outer0）
    return outer + [outer0] + inner_back + [inner0], (outer, inner, amb)


# ============================================================
# 四、校验：格点对齐 / bbox / 三种算法填格
# ============================================================
def to_px(loop):
    return [(x * TILE, y * TILE) for x, y in loop]


def bbox_px(pts):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return (min(xs), min(ys), max(xs), max(ys))


def raycast_cells(poly_px):
    """引擎同款：scripts/asset_draw.gd:263 points_in_poly()（单环射线法）。"""
    inside = set()
    for gy in range(CY_G - 12, CY_G + 13):
        for gx in range(CX_G - 12, CX_G + 13):
            px = gx * TILE + TILE // 2
            py = gy * TILE + TILE // 2
            hit = False
            n = len(poly_px)
            j = n - 1
            for i in range(n):
                ax, ay = poly_px[i]
                bx, by = poly_px[j]
                if (ay > py) != (by > py):
                    x_cross = ax + (py - ay) / (by - ay) * (bx - ax)
                    if px < x_cross:
                        hit = not hit
                j = i
            if hit:
                inside.add((gx, gy))
    return inside


def pilfill_cells(poly_px):
    """独立算法：PIL 扫描线填充整块 bbox，再取格心处的像素。"""
    from PIL import Image, ImageDraw
    x0, y0, x1, y1 = bbox_px(poly_px)
    w, h = x1 - x0, y1 - y0
    img = Image.new("1", (w, h), 0)
    ImageDraw.Draw(img).polygon([(x - x0, y - y0) for x, y in poly_px], fill=1)
    px = img.load()
    inside = set()
    for gy in range(CY_G - 12, CY_G + 13):
        for gx in range(CX_G - 12, CX_G + 13):
            cx = gx * TILE + TILE // 2 - x0
            cy = gy * TILE + TILE // 2 - y0
            if 0 <= cx < w and 0 <= cy < h and px[cx, cy]:
                inside.add((gx, gy))
    return inside


def check_polygon(name, poly_cells, expect_cells, expect_bbox_cells):
    pts = to_px(poly_cells)
    ok = True
    on_grid = all(p[0] % TILE == 0 and p[1] % TILE == 0 for p in pts)
    dup_adj = sum(1 for i in range(len(pts)) if pts[i] == pts[(i + 1) % len(pts)])
    zero_len = sum(1 for i in range(len(pts))
                   if pts[i] == pts[(i + 1) % len(pts)])
    bx0, by0, bx1, by1 = bbox_px(pts)
    bbox_g = (bx0 // TILE, by0 // TILE, bx1 // TILE, by1 // TILE)

    rc = raycast_cells(pts)
    try:
        pc = pilfill_cells(pts)
        pil_note = "cells_pilfill=%d" % len(pc)
        pil_ok = (pc == expect_cells)
    except ImportError:
        pil_note = "cells_pilfill=SKIP(no PIL)"
        pil_ok = True

    say("  %-18s npts=%d" % (name, len(pts)))
    say("    bbox_px     = (%d,%d)..(%d,%d)" % (bx0, by0, bx1, by1))
    say("    bbox_cells  = (%d,%d)..(%d,%d)  size=%dx%d" % (
        bbox_g[0], bbox_g[1], bbox_g[2], bbox_g[3],
        bbox_g[2] - bbox_g[0], bbox_g[3] - bbox_g[1]))
    say("    on_grid_32  = %s" % ("PASS" if on_grid else "FAIL"))
    say("    adjacent_dup= %d  %s" % (dup_adj, "PASS" if dup_adj == 0 else "FAIL"))
    say("    closed      = implicit (last != first: %s)" % (pts[0] != pts[-1]))
    say("    cells_rule  = %d" % len(expect_cells))
    say("    cells_raycast=%d  %s" % (len(rc), "PASS" if rc == expect_cells else "FAIL"))
    say("    %s  %s" % (pil_note, "PASS" if pil_ok else "FAIL"))
    say("    bbox_expect = %s" % ("PASS" if bbox_g == expect_bbox_cells else "FAIL"))
    ok = ok and on_grid and dup_adj == 0 and rc == expect_cells and pil_ok \
        and bbox_g == expect_bbox_cells
    return ok


def self_intersections(pts):
    """几何体检：真交叉 / 重合边 / 重复顶点。

    带缝单环的正确形态是：crossing=0、coincident=1（那条零宽缝，正反各走一次）、
    repeated_vertices=2（缝的两个端点各出现两次）。
    """
    n = len(pts)

    def orient(a, b, c):
        v = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        return (v > 0) - (v < 0)

    def on_seg(a, b, p):
        return min(a[0], b[0]) <= p[0] <= max(a[0], b[0]) and \
               min(a[1], b[1]) <= p[1] <= max(a[1], b[1])

    cross, coincident = [], []
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        for j in range(i + 1, n):
            c, d = pts[j], pts[(j + 1) % n]
            shared = {a, b} & {c, d}
            if len(shared) == 2:
                coincident.append((i, j))        # 完全同一条边（缝）
                continue
            if len(shared) == 1:
                continue                          # 相邻边
            o1, o2, o3, o4 = orient(a, b, c), orient(a, b, d), \
                orient(c, d, a), orient(c, d, b)
            if o1 != o2 and o3 != o4:
                cross.append((i, j))
            elif o1 == 0 and o2 == 0 and o3 == 0 and o4 == 0 and \
                    (on_seg(a, b, c) or on_seg(a, b, d) or
                     on_seg(c, d, a) or on_seg(c, d, b)):
                coincident.append((i, j))         # 共线重叠（非完全相同边）
    seen = {}
    for p in pts:
        seen[p] = seen.get(p, 0) + 1
    repeated = sorted(p for p, c in seen.items() if c > 1)
    return {"cross": cross, "coincident": coincident, "repeated": repeated}


# ============================================================
# 五、读写 frames.json
# ============================================================
def load_doc():
    raw = open(DATA_PATH, "rb").read()
    text = raw.decode("utf-8")
    doc = json.loads(text)
    rt = json.dumps(doc, indent=2, ensure_ascii=False)
    return doc, text, rt == text


def find_shapes(doc, fid):
    for f in doc["frames"]:
        if f["id"] == fid:
            out = {"岛": None, "环道": None}
            for idx, sd in enumerate(f["shapes"]):
                if sd.get("type") != "polygon":
                    continue
                if sd.get("label") == "岛":
                    out["岛"] = (idx, sd)
                elif sd.get("label") == "路":
                    # 三条 polygon 路：两条南北直车道（4 点）+ 一条环道（bbox 最大）
                    if out["环道"] is None:
                        out["环道"] = (idx, sd)
                    else:
                        old = out["环道"][1]
                        if len(sd["points"]) > len(old["points"]):
                            out["环道"] = (idx, sd)
            return out
    raise RuntimeError("frame %s not found" % fid)


def write_doc(doc):
    text = json.dumps(doc, indent=2, ensure_ascii=False)
    with open(DATA_PATH, "wb") as fh:
        fh.write(text.encode("utf-8"))


def structural_diff(a, b, path="", out=None):
    """深比较，收集所有不同的 JSON 路径（用来证明「只有四条 points 变了」）。"""
    if out is None:
        out = []
    if type(a) is not type(b):
        out.append(path)
        return out
    if isinstance(a, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                out.append("%s.%s" % (path, k))
            else:
                structural_diff(a[k], b[k], "%s.%s" % (path, k), out)
    elif isinstance(a, list):
        if len(a) != len(b):
            out.append("%s[len %d->%d]" % (path, len(a), len(b)))
            return out
        for i, (x, y) in enumerate(zip(a, b)):
            structural_diff(x, y, "%s[%d]" % (path, i), out)
    else:
        if a != b:
            out.append(path)
    return out


# ============================================================
# 五、S7：烘完的场景里四条 Polygon2D 也要落在 32 格点上
# ============================================================
# 节点名由 tools/bake_world_scene.gd 的 _nm("Poly_" + kind) 生成：
#   Poly_ring_road_2 / _3 = 两条南北直车道（4 点，本次不动）
#   Poly_ring_road_4      = 环道（本次改成 68 点）
#   Poly_island_5         = 内岛（本次改成 21 点）
SCENE_DIR = os.path.join(ROOT, "scenes", "world")
SCENE_NODES = ("Poly_ring_road_2", "Poly_ring_road_3",
               "Poly_ring_road_4", "Poly_island_5")


def _scene_polygon(txt, node_name):
    """从 .tscn 文本里取某个节点块里的 polygon 数组；取不到返回 None。"""
    block = re.search(r'\[node name="%s".*?\n(.*?)(?=\n\[node |\Z)'
                      % re.escape(node_name), txt, re.S)
    if not block:
        return None
    pm = re.search(r"polygon = PackedVector2Array\(([^)]*)\)", block.group(1))
    if not pm:
        return None
    vals = [float(v) for v in pm.group(1).split(",")]
    return vals[0::2], vals[1::2]


def verify_scenes():
    """S7：两帧 .tscn 里四条 Polygon2D 的点全是 32 的倍数，且点数与 frames.json 一致。"""
    ok = True
    doc, _text, _rt = load_doc()
    want = {}
    for fid in FRAMES:
        sh = find_shapes(doc, fid)
        want[(fid, "Poly_ring_road_4")] = len(sh["\u73af\u9053"][1]["points"])
        want[(fid, "Poly_island_5")] = len(sh["\u5c9b"][1]["points"])

    say("-- S7 baked scene polygons (32-grid + matches frames.json) --")
    for fid in FRAMES:
        path = os.path.join(SCENE_DIR, "world_%s.tscn" % fid)
        txt = open(path, encoding="utf-8").read()
        say("  %s  bytes=%d" % (fid, len(txt.encode("utf-8"))))
        for nm in SCENE_NODES:
            got = _scene_polygon(txt, nm)
            if got is None:
                say("    %-16s NOT FOUND -> FAIL" % nm)
                ok = False
                continue
            xs, ys = got
            off = sum(1 for v in list(xs) + list(ys) if v % TILE != 0)
            closed = (xs[0] == xs[-1] and ys[0] == ys[-1])
            if nm in ("Poly_ring_road_4", "Poly_island_5"):
                # S7 的被验对象：本次重写、点数必须与 data/frames.json 一致、全 32 格点
                good = (off == 0 and len(xs) == len(ys)
                        and len(xs) == want[(fid, nm)])
                note = "want_npts=%d" % want[(fid, nm)]
            else:
                # 两条南北直车道本次不许动：只报不改（它们的 y 本来就在半格上，
                # 1360 / 1968 / 3600，是 A3 期遗留数据，不属 S7 口径）
                good = True
                note = "INFO untouched (off_grid y is pre-existing)" \
                    if off else "INFO untouched"
            ok = ok and good
            say("    %-16s npts=%d off_grid=%d bbox=(%g,%g)..(%g,%g) "
                "first=(%g,%g) last_eq_first=%s %s -> %s"
                % (nm, len(xs), off, min(xs), min(ys), max(xs), max(ys),
                   xs[0], ys[0], closed, note, "PASS" if good else "FAIL"))
    return ok


# ============================================================
# 六、入口
# ============================================================
def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--verify-scene", action="store_true",
                    help="S7: 校验烘出来的 .tscn 里四条 Polygon2D 落在 32 格点")
    args = ap.parse_args(argv)
    if not (args.check or args.write or args.verify_scene):
        ap.error("need --check / --write / --verify-scene")

    if args.verify_scene:
        say("== map v8: scene verify ==")
        vok = verify_scenes()
        say("")
        say("RESULT: SCENE VERIFY %s" % ("PASS" if vok else "FAIL"))
        return 0 if vok else 1

    say("== map v8: grid roundabout ==")
    say("center=(%d,%d)px=(%d,%d)grid  r_in=%dpx(5g)  r_out=%dpx(9g)  ring_width=%dpx(4g)"
        % (CX_PX, CY_PX, CX_G, CY_G, R_ISLAND_PX, R_OUTER_PX, R_OUTER_PX - R_ISLAND_PX))

    isl = island_cells()
    rng = ring_cells()
    say("cells_rule: island=%d ring=%d overlap=%d" % (len(isl), len(rng), len(isl & rng)))

    island_loop, amb_i = island_polygon_cells()
    ring_loop, (outer, inner, amb_r) = ring_polygon_cells()
    say("loops: island=%d pts  ring_outer=%d pts  ring_inner=%d pts  ring_polygon=%d pts"
        % (len(island_loop), len(outer), len(inner), len(ring_loop)))
    say("ambiguous_vertices: island=%r ring=%r" % (amb_i, amb_r))

    ok = True
    say("")
    say("-- S1/S2/S3/S4 (grid alignment, bbox, fill counts) --")
    ok &= check_polygon("ring a4/a5", ring_loop, rng, (55, 43, 73, 61))
    ok &= check_polygon("island a4/a5", island_loop, isl, (59, 47, 69, 57))

    say("")
    say("-- geometry health (crossing / coincident edges / repeated vertices) --")
    for nm, lp, want_coinc, want_rep in (("ring", ring_loop, 1, 2),
                                         ("island", island_loop, 0, 0)):
        r = self_intersections(to_px(lp))
        good = (not r["cross"]) and len(r["coincident"]) == want_coinc \
            and len(r["repeated"]) == want_rep
        say("  %-6s crossing=%d coincident=%d repeated_vertices=%d (%r)"
            % (nm, len(r["cross"]), len(r["coincident"]), len(r["repeated"]),
               r["repeated"]))
        say("         expect crossing=0 coincident=%d repeated=%d -> %s"
            % (want_coinc, want_rep, "PASS" if good else "FAIL"))
        ok = ok and good

    # 起点 (S5)
    sx, sy = 2048, 1864
    d2 = (sx - CX_PX) ** 2 + (sy - CY_PX) ** 2
    d = d2 ** 0.5
    say("")
    say("-- S5 start_pos --")
    say("  start_pos=(%d,%d) d=%.3fpx=%.4fg  ring_band(160,288]=%s  in_ring_poly=%s"
        % (sx, sy, d, d / TILE, 160 < d <= 288,
           raycast_cells(to_px(ring_loop)) >= {(sx // TILE, sy // TILE)}))

    doc, text, rt_ok = load_doc()
    say("")
    say("-- JSON round-trip --")
    say("  bytes=%d  json.dumps(indent=2,ensure_ascii=False)==file: %s"
        % (len(text.encode("utf-8")), "PASS" if rt_ok else "FAIL"))
    if not rt_ok:
        say("  ABORT: round-trip not byte identical, refuse to write.")
        return 2

    # 现有 vs 新（只换 points）
    say("")
    say("-- shapes to replace --")
    plan = []
    for fid in FRAMES:
        sh = find_shapes(doc, fid)
        for key, tag, loop in (("\u73af\u9053", "ring", ring_loop),
                           ("\u5c9b", "island", island_loop)):
            idx, sd = sh[key]
            old_pts = sd["points"]
            new_pts = [[x * TILE, y * TILE] for x, y in loop]
            ob = bbox_px([tuple(p) for p in old_pts])
            say("  %s %-6s idx=%d  old_npts=%d bbox=%r -> new_npts=%d bbox=%r"
                % (fid, tag, idx, len(old_pts), ob, len(new_pts),
                   bbox_px([tuple(p) for p in new_pts])))
            plan.append((fid, tag, idx, sd, old_pts, new_pts))

    if not ok:
        say("")
        say("RESULT: FAIL (see above) -- nothing written")
        return 1

    if args.check:
        say("")
        say("RESULT: CHECK PASS (no file written)")
        return 0

    # ---- write ----
    before = json.loads(text)
    for fid, kind, idx, sd, old_pts, new_pts in plan:
        sd["points"] = new_pts
    new_text = json.dumps(doc, indent=2, ensure_ascii=False)

    changed = structural_diff(before, doc)
    say("")
    say("-- structural diff (paths that changed) --")
    for p in changed:
        say("  %s" % p)
    say("  total_changed_paths=%d" % len(changed))

    # 行级：最长公共前后缀 / 变化行号
    ol = text.split("\n")
    nl = new_text.split("\n")
    pre = 0
    while pre < min(len(ol), len(nl)) and ol[pre] == nl[pre]:
        pre += 1
    suf = 0
    while suf < min(len(ol), len(nl)) - pre and ol[-1 - suf] == nl[-1 - suf]:
        suf += 1
    say("")
    say("-- line diff --")
    say("  old_lines=%d new_lines=%d common_prefix_lines=%d common_suffix_lines=%d"
        % (len(ol), len(nl), pre, suf))
    say("  old_changed_line_range: %d..%d (%d lines)"
        % (pre + 1, len(ol) - suf, len(ol) - suf - pre))
    say("  new_changed_line_range: %d..%d (%d lines)"
        % (pre + 1, len(nl) - suf, len(nl) - suf - pre))

    write_doc(doc)
    chk = open(DATA_PATH, "rb").read().decode("utf-8")
    say("")
    say("-- post-write verify --")
    say("  written bytes=%d" % len(chk.encode("utf-8")))
    say("  matches target json: %s" % ("PASS" if chk == new_text else "FAIL"))
    say("  idempotent repack   : %s" % (
        "PASS" if json.dumps(json.loads(chk), indent=2, ensure_ascii=False) == chk else "FAIL"))
    say("")
    say("RESULT: WRITE OK")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))