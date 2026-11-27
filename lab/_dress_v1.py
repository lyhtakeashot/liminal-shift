"""dress v1 — 五帧共用的「山 / 围栏 / 空房」装饰草稿（只增不改）。

用法:
  python lab/_dress_v1.py            # 只打印计划（不写盘）
  python lab/_dress_v1.py --check    # 计划 + 逐格占用体检（不写盘）
  python lab/_dress_v1.py --selftest # 用空装饰跑一遍写盘器，证明「不改一个字节」
  python lab/_dress_v1.py --write    # 落盘 data/frames.json + _ref/houses/houses_data.json

硬约束（任务书 §1/§3）:
  · 同一装饰在 a1..a5 的 rect/polygon 顶点逐字节相同（本脚本只构造一次，深拷贝进五帧）
  · 不许有看不见的墙 ⇒ 每种装饰都走查过渲染分支（见 SHAPE_NOTES）
  · 禁用格：任何一帧的路 / 河 / 既有实心 / 受保护圈（起点、hotspot、NPC、旁听、房屋 lot）
  · 允许压：田块（a1–a3 的田瓦，反馈里记账）；允许越界（lead 2026-11-27 放宽）

SHAPE_NOTES（渲染分支走查，scripts/world_view.gd）:
  · 山/围栏用 polygon 而不是 rect：world_view.gd:228 `_is_standing_rect` 只把
    「solid 且 w<=32 且 h<=64」的 rect 当前景小件画；:243 `elif label != "": pass`
    让**带 label 而尺寸超标的 rect 两边都不画 ⇒ 变成看不见的墙**。
    1 格厚的长 rect 一定超标（12 格长 = 384px），所以围栏只能用 polygon（走 :269 分支，
    label 认不出贴图就 draw_colored_polygon 兜底，永远画得出来）。
  · 山的 label 是「山」：asset_draw.gd:100 POLYGON_TILE_KIND 里没有「山」⇒ 纯色降级
    （美术未交山地表瓦，缺口已登记在反馈文档），这是既有约定，不是本脚本引入的。
  · 空房用 type:"house" + houses_data 里 doors/gate 全空 ⇒ 网格 D=0/G=0，外墙闭合
    （四角虽有 1 格缺口，但两墙在角点各自占满整格，28px 的 probe 过不了对顶点）
    ⇒ 玩家进不去、不需要 interior 场景。既有先例：shen_a5「封门」。
"""
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _dress_verify import (TILE, GW, GH, CHAR_RADIUS, load_frames, load_houses,
                           solid_rects_of_frame, is_free, house_wall_cells)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRAMES_PATH = os.path.join(ROOT, "data", "frames.json")
HOUSES_PATH = os.path.join(ROOT, "_ref", "houses", "houses_data.json")

MOUNT_COLOR = "#4b5340"
RIDGE_COLOR = "#5f6a4d"
FENCE_COLOR = "#6b5a44"

# ---------------------------------------------------------------- 装饰清单
# 山：bbox（世界像素）+ 脊线形状种子；宽 12~14 格、高 5~9 格（§2: 8~14 × 5~9）
# 允许越界（lead 2026-11-27 放宽）：东岭·中 压东沿 1 格，西山·北 压西沿 2 格，南屏 压南沿到 row112
MOUNTAINS = [
    # name          x0     y0     x1     y1    seed
    ("东岭·北", 3968, 672, 4416, 928, 0),       # 列 124..137 行 21..28
    ("东岭·中", 4448, 928, 4832, 1184, 2),      # 列 139..150 行 29..36（东沿越界 1 格）
    ("东岭·南", 3904, 1184, 4288, 1408, 4),     # 列 122..133 行 37..43
    ("东岭·东南", 4320, 1248, 4704, 1440, 1),   # 列 135..146 行 39..44
    ("西山·北", -64, 1728, 352, 1888, 3),       # 列 -2..10 行 54..58（西沿越界 2 格）
    ("南屏·一", 256, 3360, 704, 3616, 5),       # 列 8..21 行 105..112
    ("南屏·二", 960, 3360, 1408, 3616, 2),      # 列 30..43
    ("南屏·三", 2240, 3360, 2688, 3616, 0),     # 列 70..83
    ("南屏·四", 2880, 3360, 3328, 3616, 3),     # 列 90..103
    ("南屏·五", 3584, 3360, 4032, 3616, 1),     # 列 112..125
    ("南屏·六", 4224, 3360, 4672, 3616, 4),     # 列 132..145
]

# 围栏：1 格厚多边形（x0,y0,x1,y1 内切一条 32px 带）；段间留 ≥2 格当门
FENCES = [
    ("山脚·南一", 256, 3328, 608, 3360),
    ("山脚·南二", 832, 3328, 1184, 3360),
    ("山脚·南三", 2432, 3328, 2784, 3360),
    ("山脚·南四", 3584, 3328, 3936, 3360),
    ("东岭脚·北", 3904, 1440, 4256, 1472),
    ("东岭脚·南", 4352, 1440, 4736, 1472),
    ("田埂·南一", 1728, 3072, 1760, 3488),
    ("田埂·南二", 2112, 3072, 2144, 3488),
    ("北街·院墙", 3488, 1248, 3520, 1472),
]

# 空房：shell（lot 左上角世界像素 + 格数）；doors/gate 全空 ⇒ 封门
HOUSES = [
    ("empty_s1", "空房 · 南街西", 960, 1728, 10, 5),
    ("empty_s2", "空房 · 南街中", 3584, 1728, 10, 5),
    ("empty_s3", "空房 · 南街东", 3968, 1728, 10, 5),
    ("empty_s4", "空房 · 南街尽东", 4384, 1728, 10, 5),
    ("empty_n1", "空房 · 北街西", 3104, 1248, 11, 7),
    ("empty_n2", "空房 · 北街东", 3552, 1248, 11, 7),
]

EMPTY_HOUSE_TEXT = ("门板上挂着一把锈锁，锁孔里塞着干土。窗户钉着木条，玻璃上糊的报纸已经脆了。"
                    "推一下，门缝里透出来的是空腔的回声——里头什么都没有。")


# ---------------------------------------------------------------- 几何构造
def ridge_poly(x0, y0, x1, y1, seed):
    """锯齿轮廓：底边在 y1（可能是界外），脊线在 y0 附近起伏。"""
    w = float(x1 - x0)
    h = float(y1 - y0)
    prof = [0.62, 0.00, 0.34, 0.06, 0.46, 0.20, 0.55]
    prof = prof[(seed % 5):] + prof[:(seed % 5)]
    xs = [0.00, 0.16, 0.34, 0.52, 0.70, 0.86, 1.00]
    pts = [[x0, y1]]
    for fx, fy in zip(xs, prof):
        px = x0 + w * fx
        py = y0 + h * fy
        pts.append([int(round(px / 8.0)) * 8, int(round(py / 8.0)) * 8])
    pts.append([x1, y1])
    return pts


def ridge_band(x0, y0, x1, y1, seed):
    """山脊亮带：沿脊线往下 0.34h 的一条带（非实心，只画）。"""
    base = ridge_poly(x0, y0, x1, y1, seed)
    pts = [p for p in base[1:-1]]
    low = int(round((y0 + (y1 - y0) * 0.62) / 8.0)) * 8
    pts = pts + [[x1 - 8, low], [x0 + 8, low]]
    return pts


def mountain_shapes():
    out = []
    for name, x0, y0, x1, y1, seed in MOUNTAINS:
        out.append({"type": "polygon", "label": "山", "solid": True,
                    "color": MOUNT_COLOR, "note": name,
                    "points": ridge_poly(x0, y0, x1, y1, seed)})
        out.append({"type": "polygon", "label": "", "solid": False,
                    "color": RIDGE_COLOR, "note": name + " · 山脊",
                    "points": ridge_band(x0, y0, x1, y1, seed)})
    return out


def fence_shapes():
    out = []
    for name, x0, y0, x1, y1 in FENCES:
        out.append({"type": "polygon", "label": "围栏", "solid": True,
                    "color": FENCE_COLOR, "note": name,
                    "points": [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]})
    return out


def house_shape(entry):
    hid, name, px, py, w, h = entry
    return {"type": "house", "id": hid, "pos": [px, py], "solid": True}


def house_shell(entry):
    hid, name, px, py, w, h = entry
    return {
        "id": hid,
        "name": name + "（封门 · 无 interior）",
        "lot": [0, 0, w - 1, h - 1],
        "wings": [[0, 0, w, h]],
        "partitions": [],
        "doors": [],
        "gate": [],
        "rooms": [],
        "furniture": [],
        "clue": [],
        "story": "一间空房。门窗都钉着，锁是锈的。里头没有家具、没有地铺，也没有人住过的痕迹——"
                 "或者说，痕迹被人清干净了。",
        "note": "dress v1 装饰草稿：纯 shell，doors/gate 全空 ⇒ 网格 D=0/G=0、外墙闭合，"
                "玩家进不去；无 furniture、无 interior 场景、无线索格。五帧同址同尺寸（§1 不变量）。",
    }


def house_hotspot(entry):
    hid, name, px, py, w, h = entry
    return {
        # 热点放在房子「南面门外一格」的空地上（不是墙里），保证站得到
        "pos": [px + (w * TILE) // 2, py + h * TILE + TILE // 2],
        "title": name + " · 门锁着",
        "reach": 72,
        "text": EMPTY_HOUSE_TEXT,
    }


def all_new_shapes():
    return mountain_shapes() + fence_shapes() + [house_shape(e) for e in HOUSES]


# ---------------------------------------------------------------- 占用体检
def build_masks(frames, houses):
    """逐格占用掩码：road / water / lot / field / solid(任一帧) / 每帧自由表。"""
    road, water, lot, field = set(), set(), set(), set()
    free = {}

    def mark(bag, x0, y0, x1, y1):
        for gy in range(int(y0 // TILE), int((y1 - 1) // TILE) + 1):
            for gx in range(int(x0 // TILE), int((x1 - 1) // TILE) + 1):
                bag.add((gx, gy))

    def poly_cells(pts):
        out = set()
        for gy in range(GH):
            cy = gy * TILE + TILE / 2.0
            for gx in range(GW):
                cx = gx * TILE + TILE / 2.0
                inside = False
                n = len(pts)
                for i in range(n):
                    x1, y1 = pts[i]
                    x2, y2 = pts[(i + 1) % n]
                    if (y1 > cy) != (y2 > cy):
                        xx = x1 + (cy - y1) * (x2 - x1) / (y2 - y1)
                        if cx < xx:
                            inside = not inside
                if inside:
                    out.add((gx, gy))
        return out

    solid = set()
    for f in frames:
        rects = solid_rects_of_frame(f, houses)
        fmap = [[is_free(rects, gx * TILE + TILE / 2.0, gy * TILE + TILE / 2.0)
                 for gx in range(GW)] for gy in range(GH)]
        free[f["id"]] = fmap
        for gy in range(GH):
            for gx in range(GW):
                if not fmap[gy][gx]:
                    solid.add((gx, gy))
        for s in f["shapes"]:
            st, lab = s.get("type"), (s.get("label") or "")
            if st == "rect" and s.get("road"):
                x, y, w, h = s["rect"]
                mark(road, x, y, x + w, y + h)
            elif st == "rect" and lab == "" and not s.get("road") and s.get("solid") is False:
                x, y, w, h = s["rect"]
                mark(field, x, y, x + w, y + h)
            elif st == "polygon" and "路" in lab:
                road |= poly_cells(s["points"])
            elif st == "polygon" and lab == "河":
                water |= poly_cells(s["points"])
            elif st == "house":
                hd = houses[s["id"]]
                lx, ly, lw, lh = hd["lot"]
                bx, by = int(s["pos"][0] // TILE + lx), int(s["pos"][1] // TILE + ly)
                for gy in range(by, by + int(lh) + 1):
                    for gx in range(bx, bx + int(lw) + 1):
                        lot.add((gx, gy))
    # 坝
    for f in frames:
        for s in f["shapes"]:
            if s.get("type") == "rect" and s.get("label") == "坝":
                x, y, w, h = s["rect"]
                mark(water, x, y, x + w, y + h)
                break
    return free, road, water, lot, field, solid


def protected_cells(frames, houses):
    """§3 保护圈：起点 ±3 格、hotspot 圆心 ±2 格、NPC ±2 格、旁听 zone 圆心 ±1 格。"""
    prot = set()

    def disk(cx, cy, r_px):
        for dy in range(-int(r_px // TILE) - 1, int(r_px // TILE) + 2):
            for dx in range(-int(r_px // TILE) - 1, int(r_px // TILE) + 2):
                px = (cx // TILE + dx) * TILE + TILE / 2.0
                py = (cy // TILE + dy) * TILE + TILE / 2.0
                if abs(px - cx) <= r_px + TILE and abs(py - cy) <= r_px + TILE:
                    prot.add((int(px // TILE), int(py // TILE)))

    def cell(cx, cy, pad=0):
        gx, gy = int(cx // TILE), int(cy // TILE)
        for dy in range(-pad, pad + 1):
            for dx in range(-pad, pad + 1):
                prot.add((gx + dx, gy + dy))

    doc = load_frames()
    sx, sy = doc["start_pos"]
    cell(sx, sy, 3)
    for f in frames:
        for h in f.get("hotspots", []):
            cell(h["pos"][0], h["pos"][1], 2)
        for z in f.get("hearsay", []):
            cell(z["at"][0], z["at"][1], 1)
    npcs = json.load(open(os.path.join(ROOT, "data", "npc.json"), encoding="utf-8"))["npcs"]
    for n in npcs:
        cell(n["pos"][0], n["pos"][1], 2)
    # 房屋门口通道：门/院门格及其外侧 2 格
    for hid, hd in houses.items():
        pass
    return prot


def footprint_cells(shapes, houses):
    """新装饰的实心格集合（与 D1 同一口径：格心 probe）。"""
    out = set()
    rects = solid_rects_of_frame({"shapes": shapes}, houses)
    for gy in range(GH):
        for gx in range(GW):
            if not is_free(rects, gx * TILE + TILE / 2.0, gy * TILE + TILE / 2.0):
                out.add((gx, gy))
    return out


def check():
    doc = load_frames()
    frames = doc["frames"]
    houses = load_houses()
    free, road, water, lot, field, solid = build_masks(frames, houses)
    prot = protected_cells(frames, houses)
    shapes = all_new_shapes()
    newhouses = [house_shell(e) for e in HOUSES]
    house_map = dict(houses)
    for h in newhouses:
        house_map[h["id"]] = h
    cells = footprint_cells(shapes, house_map)

    bad = {"road": set(), "water": set(), "solid": set(), "prot": set(), "lot": set()}
    ok_field = set()
    ok_free = set()
    for c in cells:
        if c in road:
            bad["road"].add(c)
        if c in water:
            bad["water"].add(c)
        if c in solid:
            bad["solid"].add(c)
        if c in prot:
            bad["prot"].add(c)
        if c in lot:
            bad["lot"].add(c)
        if c in field:
            ok_field.add(c)
        if all(free[f["id"]][c[1]][c[0]] for f in frames):
            ok_free.add(c)

    print("== 新装饰实心格 ==")
    print("  合计 %d 格（山 %d / 围栏 %d / 空房 %d）" % (
        len(cells),
        len(footprint_cells(mountain_shapes(), house_map)),
        len(footprint_cells(fence_shapes(), house_map)),
        len(footprint_cells([house_shape(e) for e in HOUSES], house_map)),
    ))
    print("  压田块 %d 格（a1–a3 田瓦被盖，反馈记账）" % len(ok_field))
    print("  五帧本来就空着 %d 格" % len(ok_free))
    for k in ("road", "water", "solid", "prot", "lot"):
        s = sorted(k for k in bad[k])
        print("  FORBIDDEN %-6s %d 格 %s" % (k, len(bad[k]), s[:12]))
    print()
    print("== 逐项 ==")
    for name, shp in [(m[0], [x for x in mountain_shapes() if x.get("note", "").startswith(m[0])])
                      for m in MOUNTAINS]:
        fc = footprint_cells(shp, house_map)
        fld = len(fc & field)
        print("  山 %-10s 实心 %3d 格  压田 %3d  违禁 %d" % (name, len(fc), fld,
              len(fc & (road | water | solid | prot | lot))))
    for name, shp in [(f[0], [x for x in fence_shapes() if x.get("note") == f[0]]) for f in FENCES]:
        fc = footprint_cells(shp, house_map)
        print("  栏 %-12s 实心 %3d 格  压田 %3d  违禁 %d" % (name, len(fc), len(fc & field),
              len(fc & (road | water | solid | prot | lot))))
    for e in HOUSES:
        fc = footprint_cells([house_shape(e)], house_map)
        print("  房 %-10s 实心 %3d 格  压田 %3d  违禁 %d" % (e[0], len(fc), len(fc & field),
              len(fc & (road | water | solid | prot | lot))))
    total_bad = sum(len(v) for v in bad.values())
    print()
    print("VERDICT %s" % ("OK" if total_bad == 0 else "COLLISIONS=%d" % total_bad))
    # 明细：违禁格清单（方便改坐标）
    seen = set()
    for k in ("solid", "prot", "road", "water", "lot"):
        for c in sorted(bad[k]):
            if c in seen:
                continue
            seen.add(c)
            print("    BAD cell (%d,%d) px(%d,%d)" % (c[0], c[1], c[0] * TILE, c[1] * TILE))
    return total_bad


# ---------------------------------------------------------------- 写盘（只增不改）
def _skip_ws(t, i):
    while i < len(t) and t[i] in " \t\r\n":
        i += 1
    return i


def parse_spans(t):
    """极简 JSON 扫描器：返回 {path: (open_idx, close_idx, item_count)}，path 用 tuple。"""
    spans = {}

    def val(i, path):
        i = _skip_ws(t, i)
        ch = t[i]
        if ch == "{":
            i += 1
            while True:
                i = _skip_ws(t, i)
                if t[i] == "}":
                    return i + 1
                j = i
                assert t[j] == '"'
                i += 1
                while t[i] != '"':
                    i += 2 if t[i] == "\\" else 1
                key = json.loads(t[j:i + 1])
                i = _skip_ws(t, i + 1)
                assert t[i] == ":"
                i = val(i + 1, path + (key,))
                i = _skip_ws(t, i)
                if t[i] == ",":
                    i += 1
                    continue
                assert t[i] == "}"
                return i + 1
        if ch == "[":
            start = i
            i += 1
            n = 0
            while True:
                i = _skip_ws(t, i)
                if t[i] == "]":
                    spans[path] = (start, i, n)
                    return i + 1
                i = val(i, path + (n,))
                n += 1
                i = _skip_ws(t, i)
                if t[i] == ",":
                    i += 1
                    continue
                assert t[i] == "]"
                spans[path] = (start, i, n)
                return i + 1
        if ch == '"':
            i += 1
            while t[i] != '"':
                i += 2 if t[i] == "\\" else 1
            return i + 1
        while i < len(t) and t[i] not in ",]} \t\r\n":
            i += 1
        return i

    val(0, ())
    return spans


def _indent_block(obj, base_indent, item_indent):
    """把 dict 序列化成「以 item_indent 空格起头、后续行同样缩进」的文本。"""
    pad = " " * item_indent if isinstance(item_indent, int) else item_indent
    raw = json.dumps(obj, ensure_ascii=False, indent=2)
    return "\n".join(pad + ln for ln in raw.split("\n"))


def insert_into_array(t, spans, path, items, item_indent):
    open_i, close_i, count = spans[path]
    # 保留 close 前的空白
    tail = close_i
    while tail > open_i and t[tail - 1] in " \t\r\n":
        tail -= 1
    ws = t[tail:close_i]
    block = ",\n".join(_indent_block(it, item_indent, item_indent) for it in items)
    ins = ((",\n" if count else "\n") + block)
    return t[:tail] + ins + ws + t[close_i:]


def write_all(apply_shapes=True, apply_houses=True):
    raw_f = open(FRAMES_PATH, "rb").read()
    txt_f = raw_f.decode("utf-8")
    doc = json.loads(txt_f)
    frames = doc["frames"]
    before = json.loads(txt_f)

    new_shapes = all_new_shapes() if apply_shapes else []
    new_hotspots = [house_hotspot(e) for e in HOUSES] if apply_shapes else []

    # --- 幂等：已经存在（几何相同）就跳过
    def sig(s):
        s2 = dict(s)
        s2.pop("note", None)
        return json.dumps(s2, ensure_ascii=False, sort_keys=True)

    applied = 0
    spans = parse_spans(txt_f)
    # 从后往前插，先算后插
    jobs = []
    for idx, f in enumerate(frames):
        have = {sig(s) for s in f["shapes"]}
        add = [s for s in new_shapes if sig(s) not in have]
        if add:
            jobs.append((("frames", idx, "shapes"), add, 8))
            for s in add:
                f["shapes"].append(s)
                applied += 1
        haveh = {json.dumps(h, ensure_ascii=False, sort_keys=True) for h in f.get("hotspots", [])}
        addh = [h for h in new_hotspots
                if json.dumps(h, ensure_ascii=False, sort_keys=True) not in haveh]
        if addh:
            jobs.append((("frames", idx, "hotspots"), addh, 8))
            f["hotspots"].extend(addh)

    # --- houses_data.json
    raw_h = open(HOUSES_PATH, "rb").read()
    houses = json.loads(raw_h.decode("utf-8"))
    have_ids = {h["id"] for h in houses}
    add_houses = ([house_shell(e) for e in HOUSES if e[0] not in have_ids]
                  if apply_houses else [])

    new_txt = txt_f
    for path, items, ind in sorted(jobs, key=lambda j: spans[j[0]][1], reverse=True):
        new_txt = insert_into_array(new_txt, spans, path, items, ind)

    # 校验：解析出来必须等于「追加后」的对象图
    expect = before
    for idx, f in enumerate(frames):
        expect["frames"][idx]["shapes"] = f["shapes"]
        expect["frames"][idx]["hotspots"] = f["hotspots"]
    ok = json.loads(new_txt) == expect

    new_houses = houses + add_houses
    htxt = json.dumps(new_houses, ensure_ascii=False, indent=2) if add_houses else raw_h.decode("utf-8")

    print("shapes_inserted=%d hotspots_inserted=%d houses_added=%d json_ok=%s"
          % (applied, sum(len(j[1]) for j in jobs if j[0][-1] == "hotspots"),
             len(add_houses), ok))
    return new_txt, htxt, ok, applied, len(add_houses)


def selftest():
    """空装饰跑写盘器 ⇒ 必须字节不变（任务书要求的「读入→写回」前置比对）。"""
    raw_f = open(FRAMES_PATH, "rb").read()
    raw_h = open(HOUSES_PATH, "rb").read()
    txt, htxt, ok, n, nh = write_all(apply_shapes=False, apply_houses=False)
    same_f = txt.encode("utf-8") == raw_f
    same_h = htxt.encode("utf-8") == raw_h
    print("SELFTEST frames_byte_identical=%s houses_byte_identical=%s (n=%d,nh=%d,json_ok=%s)"
          % (same_f, same_h, n, nh, ok))
    return same_f and same_h


def main():
    args = sys.argv[1:]
    if "--check" in args:
        check()
        return
    if "--selftest" in args:
        selftest()
        return
    if "--write" in args:
        if not selftest():
            print("ABORT：写盘器不自洽（改坏了不该改的字节）")
            sys.exit(2)
        txt, htxt, ok, n, nh = write_all()
        if not ok:
            print("ABORT：插入后 JSON 语义校验没通过")
            sys.exit(3)
        open(FRAMES_PATH, "wb").write(txt.encode("utf-8"))
        open(HOUSES_PATH, "wb").write(htxt.encode("utf-8"))
        print("WROTE frames.json / houses_data.json")
        return
    # 默认：打印计划
    print("== 装饰计划（五帧共用同一份几何）==")
    print("山 %d 座：" % len(MOUNTAINS))
    for name, x0, y0, x1, y1, seed in MOUNTAINS:
        print("  %-10s bbox px(%d,%d)-(%d,%d)  %d×%d 格" % (
            name, x0, y0, x1, y1, (x1 - x0) // TILE, (y1 - y0) // TILE))
    print("围栏 %d 段：" % len(FENCES))
    for name, x0, y0, x1, y1 in FENCES:
        print("  %-12s px(%d,%d)-(%d,%d)  %d×%d 格" % (
            name, x0, y0, x1, y1, (x1 - x0) // TILE, (y1 - y0) // TILE))
    print("空房 %d 间：" % len(HOUSES))
    for e in HOUSES:
        print("  %-10s %s pos=%s %d×%d 格" % (e[0], e[1], (e[2], e[3]), e[4], e[5]))
    print("（--check 体检 / --write 落盘 / --selftest 字节自检）")


if __name__ == "__main__":
    main()