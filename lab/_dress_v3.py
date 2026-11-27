"""装饰 v3：星露谷式台地（只画崖带）+ 院子围栏 + 空房。

与 v2 的差别（lead 2026-11-27 定）：
  1. **顶面不上色** —— 不再有 label:"山" 的 tan 填充，台地顶面就是底下原来的地面瓦片；
     全场只画崖带（正是不上色的地方，才不像「木头箱子」）。
  2. **轮廓不规则** —— 台地 footprint 由若干「行块」组成，内陆地侧逐级进出 1~2 格，
     崖带跟着这个阶梯走（不是完美矩形）。
  3. **贴边放** —— 三座台地分别贴东北 / 东南 / 西南角，两到三面直接顶在地图边界上；
     边界那几面不放崖带（玩家本来就走不出边界），只在内陆那几面放 2 格厚崖带。
  4. 田块收小：南半铺到 gy110 的大田块统一收到 gy88 结束（gy89..110 让出来当荒地）。

用法：
  python lab/_dress_v3.py            打印计划（不落盘）
  python lab/_dress_v3.py --check    落点体检（违禁 / 压田 / 尺寸 / 门禁点）
  python lab/_dress_v3.py --selftest 空装饰跑一遍写盘器，断言两文件字节不变
  python lab/_dress_v3.py --write    剥离旧装饰 + 收田 + 写入 v3（幂等）
"""
import json
import re
import sys

sys.path.insert(0, "lab")
import _dress_verify as V
import _dress_v1 as V1
import _dress_v2 as V2

TILE, GW, GH = V.TILE, V.GW, V.GH
FRAMES_PATH = V.FRAMES_PATH
HOUSES_PATH = V.HOUSES_PATH

# ---------------------------------------------------------------- 配色
C_CLIFF = "#5d5346"      # 崖带（岩面；贴图由 lead 在 asset_draw 里接，"崖" label 已统一）
C_SHOULDER = "#a2957a"   # 坡肩（坡道缺口两侧各 1 格）
C_FENCE = "#6b5a44"      # 围栏（沿用 v1/v2）

# ---------------------------------------------------------------- 收田
# 南半大田块原本铺到 gy110；统一收到 gy88 结束（y+h = 89*32 = 2848），gy89..110 变荒地。
FIELD_BOTTOM_Y = 2848

# ---------------------------------------------------------------- 台地
# blocks = [(gy0, gy1, gx0, gx1), ...]：footprint 的行块（逐级进出 ⇒ 不规则轮廓）
# inland = 需要崖带的内陆面（"N"/"S"/"E"/"W"）；贴地图边界的那几面不放崖带
# ramp   = (面, gap_gx0, gap_gx1)：唯一的 4 格坡道缺口
PLATEAUS = [
    dict(name="西南台地",
         blocks=[(90, 91, 0, 20), (92, 93, 0, 24), (94, 105, 0, 30),
                 (106, 107, 0, 26), (108, 109, 0, 22), (110, 111, 0, 16)],
         inland=("N", "E"), ramp=("N", 9, 12),
         top=[[6, 101], [12, 101], [15, 97], [4, 97], [14, 105]]),
    dict(name="东南台地",
         blocks=[(89, 90, 129, 149), (91, 92, 125, 149), (93, 104, 119, 149),
                 (105, 106, 123, 149), (107, 108, 127, 149), (109, 111, 133, 149)],
         inland=("N", "W"), ramp=("N", 139, 142),
         top=[[134, 100], [140, 100], [143, 96], [132, 96], [141, 104]]),
    dict(name="东北台地",
         blocks=[(23, 24, 126, 149), (25, 26, 124, 149), (27, 34, 122, 149),
                 (35, 36, 124, 149)],
         inland=("N", "S", "W"), ramp=("N", 136, 139),
         top=[[130, 30], [136, 30], [142, 30], [130, 26], [136, 32]]),
]

# 院子 / 空房：沿用 v2 的东街三座（位置没动）
YARDS = V2.YARDS
HOUSE_W, HOUSE_H = V2.HOUSE_W, V2.HOUSE_H


# ---------------------------------------------------------------- footprint / 崖带
def row_spans(p):
    """blocks → {gy: (gx0, gx1)}"""
    out = {}
    for gy0, gy1, gx0, gx1 in p["blocks"]:
        for gy in range(gy0, gy1 + 1):
            out[gy] = (gx0, gx1)
    return out


def footprint(p):
    rows = row_spans(p)
    return {(gx, gy) for gy, (gx0, gx1) in rows.items() for gx in range(gx0, gx1 + 1)}


def band_cells(p):
    """崖带 = footprint 减去「从每个内陆面各内退 2 格」后的内部。"""
    rows = row_spans(p)
    inner = set(footprint(p))
    ys = sorted(rows)
    if "N" in p["inland"]:
        for gy in ys[:2]:
            inner = {c for c in inner if c[1] != gy}
    if "S" in p["inland"]:
        for gy in ys[-2:]:
            inner = {c for c in inner if c[1] != gy}
    if "E" in p["inland"]:
        inner = {c for c in inner if c[0] <= rows[c[1]][1] - 2}
    if "W" in p["inland"]:
        inner = {c for c in inner if c[0] >= rows[c[1]][0] + 2}
    return footprint(p) - inner


def ramp_gap(p):
    side, g0, g1 = p["ramp"]
    rows = row_spans(p)
    ys = sorted(rows)
    if side == "N":
        top = ys[:2]
    elif side == "S":
        top = ys[-2:]
    else:
        raise SystemExit("v3 只实现南北坡道")
    return {(gx, gy) for gy in top for gx in range(g0, g1 + 1)}


def shoulder_cells(p):
    """坡道缺口两侧各 1 格（仍然实心，只是换色）。"""
    side, g0, g1 = p["ramp"]
    rows = row_spans(p)
    ys = sorted(rows)
    top = ys[:2] if side == "N" else ys[-2:]
    out = set()
    for gy in top:
        for gx in (g0 - 1, g1 + 1):
            lo, hi = rows[gy]
            if lo <= gx <= hi:
                out.add((gx, gy))
    return out


def cells_to_rects(cells):
    """格集合 → 轴对齐矩形块（按行合并同列段，再纵向合并相同段）。"""
    if not cells:
        return []
    by_row = {}
    for gx, gy in cells:
        by_row.setdefault(gy, []).append(gx)
    runs = {}
    for gy, xs in by_row.items():
        xs.sort()
        start = prev = xs[0]
        segs = []
        for x in xs[1:]:
            if x == prev + 1:
                prev = x
                continue
            segs.append((start, prev))
            start = prev = x
        segs.append((start, prev))
        runs[gy] = segs
    # 纵向合并
    out = []
    for gy in sorted(runs):
        for seg in runs[gy]:
            merged = False
            for blk in out:
                if blk[1] == gy - 1 and blk[2] == seg[0] and blk[3] == seg[1]:
                    blk[1] = gy
                    merged = True
                    break
            if not merged:
                out.append([gy, gy, seg[0], seg[1]])
    return [(b[2], b[0], b[3], b[1]) for b in out]   # (gx0, gy0, gx1, gy1)


def _px(gx0, gy0, gx1, gy1):
    return [[gx0 * TILE, gy0 * TILE], [(gx1 + 1) * TILE, gy0 * TILE],
            [(gx1 + 1) * TILE, (gy1 + 1) * TILE], [gx0 * TILE, (gy1 + 1) * TILE]]


def _poly(points, label, solid, color, note):
    return {"type": "polygon", "label": label, "solid": solid,
            "color": color, "note": note, "points": points}


def plateau_shapes(p):
    n = p["name"]
    gap = ramp_gap(p)
    sh = shoulder_cells(p)
    band = band_cells(p) - gap - sh
    out = []
    for gx0, gy0, gx1, gy1 in cells_to_rects(band):
        out.append(_poly(_px(gx0, gy0, gx1, gy1), "崖", True, C_CLIFF,
                         "%s · 崖带 gx%d..%d/gy%d..%d" % (n, gx0, gx1, gy0, gy1)))
    for gx0, gy0, gx1, gy1 in cells_to_rects(sh):
        out.append(_poly(_px(gx0, gy0, gx1, gy1), "坡肩", True, C_SHOULDER,
                         "%s · 坡肩 gx%d/gy%d..%d" % (n, gx0, gy0, gy1)))
    return out


def all_new_shapes():
    out = []
    for p in PLATEAUS:
        out += plateau_shapes(p)
    for y in YARDS:
        out += V2.yard_shapes(y)
        out.append(V2.house_shape(y))
    return out


# ---------------------------------------------------------------- 体检
def _shrunk_copy(s):
    """内存版收田（与 shrink_fields 同口径），用于 --check 前把掩码变成落盘后的样子。"""
    if s.get("type") != "rect" or s.get("road") or (s.get("label") or ""):
        return s
    if s.get("solid") is not False:
        return s
    x, y, w, h = s["rect"]
    if y >= 1888 and y + h > FIELD_BOTTOM_Y:
        s = dict(s)
        s["rect"] = [x, y, w, FIELD_BOTTOM_Y - y]
    return s


def check():
    doc = V.load_frames()
    frames = []
    for f in doc["frames"]:
        g = dict(f)
        g["shapes"] = [_shrunk_copy(s) for s in f["shapes"] if not V2.is_v1(s)]
        g["hotspots"] = [h for h in f.get("hotspots", []) if not V2.is_v1_hotspot(h)]
        frames.append(g)
    hd = V.load_houses()
    houses = {k: v for k, v in hd.items() if not k.startswith("empty_")}
    for y in YARDS:
        houses[y["id"]] = V2.house_shell(y)
    free, road, water, lot, field, solid = V1.build_masks(frames, houses)
    prot = V1.protected_cells(frames, houses)
    forbid = road | water | solid | prot | lot

    shapes = all_new_shapes()
    cells = V1.footprint_cells(shapes, houses)
    plat = V1.footprint_cells([s for s in shapes if s.get("label") == "崖"], houses)
    shoul = V1.footprint_cells([s for s in shapes if s.get("label") == "坡肩"], houses)
    fence = V1.footprint_cells([s for s in shapes if s.get("label") == "围栏"], houses)
    hcell = V1.footprint_cells([s for s in shapes if s["type"] == "house"], houses)

    print("== v3 装饰实心格 ==")
    print("  合计 %d（崖带 %d / 坡肩 %d / 围栏 %d / 空房 %d），形状 %d 条/帧"
          % (len(cells), len(plat), len(shoul), len(fence), len(hcell), len(shapes)))
    print("  压田块 %d 格 %s" % (len(cells & field), sorted(cells & field)[:10]))
    bad = 0
    for k, bag in (("road", road), ("water", water), ("solid", solid), ("lot", lot), ("prot", prot)):
        hit = sorted(cells & bag)
        bad += len(hit)
        print("  FORBIDDEN %-6s %d %s" % (k, len(hit), hit[:10]))
    print()

    print("== 台地几何 ==")
    for p in PLATEAUS:
        fp = footprint(p)
        xs = [c[0] for c in fp]
        ys = [c[1] for c in fp]
        gap = sorted(ramp_gap(p))
        print("  %s footprint gx%d..%d / gy%d..%d（%d 格宽，%d 行）内陆面 %s"
              % (p["name"], min(xs), max(xs), min(ys), max(ys),
                 max(xs) - min(xs) + 1, max(ys) - min(ys) + 1, "".join(p["inland"])))
        print("    崖带 %d 格 / 坡肩 %d 格 / 坡道缺口 %d 格 %s"
              % (len(band_cells(p) - ramp_gap(p) - shoulder_cells(p)),
                 len(shoulder_cells(p)), len(gap), gap))
        print("    NEW-1 顶面点 %s" % (p["top"],))
    print()
    total = bad + len(cells & field)
    print("VERDICT %s" % ("OK" if total == 0 else "BAD=%d" % total))
    return total


# ---------------------------------------------------------------- 写盘
RECT_RE = re.compile(r'"rect":(\s*\[)\s*(\d+),(\s*)(\d+),(\s*)(\d+),(\s*)(\d+)(\s*\])')


def shrink_fields(t):
    """把南半大田块的底边收到 FIELD_BOTTOM_Y（只改高度，不动位置/宽度）。"""
    n = [0]

    def repl(m):
        x, y, w, h = (int(m.group(i)) for i in (2, 4, 6, 8))
        if y < 1888 or y + h <= FIELD_BOTTOM_Y:
            return m.group(0)
        nh = FIELD_BOTTOM_Y - y
        if nh <= 0 or nh == h:
            return m.group(0)
        n[0] += 1
        return '"rect":%s%d,%s%d,%s%d,%s%d%s' % (
            m.group(1), x, m.group(3), y, m.group(5), w, m.group(7), nh, m.group(9))

    return RECT_RE.sub(repl, t), n[0]


def _insert(txt, spans, doc, shapes, hots):
    def sig(s):
        s2 = dict(s)
        s2.pop("note", None)
        return json.dumps(s2, ensure_ascii=False, sort_keys=True)

    jobs = []
    n_sh = n_ho = 0
    for idx, f in enumerate(doc["frames"]):
        have = {sig(s) for s in f["shapes"]}
        add = [s for s in shapes if sig(s) not in have]
        if add:
            jobs.append((("frames", idx, "shapes"), add, 8))
            f["shapes"] = f["shapes"] + add
            n_sh += len(add)
        haveh = {json.dumps(h, ensure_ascii=False, sort_keys=True) for h in f.get("hotspots", [])}
        addh = [h for h in hots if json.dumps(h, ensure_ascii=False, sort_keys=True) not in haveh]
        if addh:
            jobs.append((("frames", idx, "hotspots"), addh, 8))
            f["hotspots"] = f.get("hotspots", []) + addh
            n_ho += len(addh)

    new_txt = txt
    for path, items, ind in sorted(jobs, key=lambda j: spans[j[0]][1], reverse=True):
        new_txt = V1.insert_into_array(new_txt, spans, path, items, ind)
    return new_txt, n_sh, n_ho


def write_all(apply=True, src=None):
    """src 给定时直接用（selftest 用），否则读盘 + 剥旧装饰 + 收田。"""
    raw_h = open(HOUSES_PATH, "rb").read()
    n_shrunk = 0
    if src is None:
        txt = open(FRAMES_PATH, "rb").read().decode("utf-8")
        if apply:
            txt = V2.strip_v1(txt)
            txt, n_shrunk = shrink_fields(txt)
    else:
        txt = src

    doc = json.loads(txt)
    shapes = all_new_shapes() if apply else []
    hots = [V2.house_hotspot(y) for y in YARDS] if apply else []
    new_txt, n_sh, n_ho = _insert(txt, V1.parse_spans(txt), doc, shapes, hots)
    ok = json.loads(new_txt) == doc

    hd = json.loads(raw_h.decode("utf-8"))
    kept = [h for h in hd if not str(h["id"]).startswith("empty_")]
    have_ids = {h["id"] for h in kept}
    if not apply:
        htxt, n_h = raw_h.decode("utf-8"), 0
    else:
        add_h = [V2.house_shell(y) for y in YARDS if y["id"] not in have_ids]
        n_h = len(add_h)
        htxt = (json.dumps(kept + add_h, ensure_ascii=False, indent=2)
                if (add_h or len(kept) != len(hd)) else raw_h.decode("utf-8"))

    print("fields_shrunk=%d shapes_inserted=%d hotspots_inserted=%d houses_added=%d json_ok=%s"
          % (n_shrunk, n_sh, n_ho, n_h, ok))
    return new_txt, htxt, ok


def selftest():
    """两条：①houses_data 用 json.dumps 重造必须字节一致；②对「已剥离+已收田」的文本空跑插入器，必须逐字节不变（幂等）。"""
    raw_f = open(FRAMES_PATH, "rb").read()
    raw_h = open(HOUSES_PATH, "rb").read()
    hd = json.loads(raw_h.decode("utf-8"))
    same_h = json.dumps(hd, ensure_ascii=False, indent=2).encode("utf-8") == raw_h
    base = shrink_fields(V2.strip_v1(raw_f.decode("utf-8")))[0]
    txt, htxt, ok = write_all(apply=False, src=base)
    same_f = txt == base and htxt.encode("utf-8") == raw_h
    print("SELFTEST frames_idempotent=%s houses_byte_identical=%s json_ok=%s"
          % (same_f, same_h, ok))
    return same_f and same_h


def gate_report():
    """给 _mdtest/dress_plateau_check.gd 生成常量（顶面点 / 崖带点 / 坡道口 / 目标点）。"""
    print("PLATEAUS_GDS = [")
    for p in PLATEAUS:
        band = sorted(band_cells(p) - ramp_gap(p) - shoulder_cells(p))
        idx = [0, len(band) // 4, len(band) // 2, 3 * len(band) // 4, len(band) - 1]
        cliff = [list(band[i]) for i in idx]
        gap = sorted(ramp_gap(p))
        outer = [gap[0][0], gap[0][1], gap[-1][0], gap[-1][1]]
        print('    {"name": "%s", "top": %s, "cliff": %s, "ramp_gap": %s, "goal": %s},'
              % (p["name"], p["top"], cliff, outer, p["top"][1]))
    print("]")
    print("# 主路带（五帧都有的东西主路 gy46..53）上的起点：")
    for p in PLATEAUS:
        print("#   %s -> ROAD_START 见下方常量" % p["name"])


def _main_usage():
    print("  python lab/_dress_v3.py           打印计划")
    print("  python lab/_dress_v3.py --check   落点体检")
    print("  python lab/_dress_v3.py --gates   打印 GDScript 常量")
    print("  python lab/_dress_v3.py --selftest")
    print("  python lab/_dress_v3.py --write")


def main():
    args = sys.argv[1:]
    if "--gates" in args:
        gate_report()
        return
    if "--check" in args:
        sys.exit(0 if check() == 0 else 2)
    if "--selftest" in args:
        sys.exit(0 if selftest() else 2)
    if "--write" in args:
        if not selftest():
            print("ABORT：写盘器不自洽")
            sys.exit(2)
        txt, htxt, ok = write_all()
        if not ok:
            print("ABORT：插入后 JSON 语义校验没通过")
            sys.exit(3)
        open(FRAMES_PATH, "wb").write(txt.encode("utf-8"))
        open(HOUSES_PATH, "wb").write(htxt.encode("utf-8"))
        print("WROTE frames.json / houses_data.json")
        return
    print("== v3 计划（五帧共用同一份几何；顶面不画东西，只画崖带）==")
    for p in PLATEAUS:
        fp = footprint(p)
        xs = [c[0] for c in fp]
        ys = [c[1] for c in fp]
        print("  %s gx%d..%d/gy%d..%d 崖带 %d 条形状，坡道 %s%d..%d"
              % (p["name"], min(xs), max(xs), min(ys), max(ys),
                 len(plateau_shapes(p)), p["ramp"][0], p["ramp"][1], p["ramp"][2]))
    for y in YARDS:
        print("  院子 %-9s gx%d..%d gy%d..%d  空房 10×5 @ 格(%d,%d)"
              % (y["id"], y["x0"], y["x1"], y["y0"], y["y1"], y["x0"] + 1, y["y0"] + 1))
    print("  合计形状 %d 条/帧" % len(all_new_shapes()))
    print("  收田：南半 5 个田块 rect 的底边收到 y=%d（gy88 结束）" % FIELD_BOTTOM_Y)


if __name__ == "__main__":
    main()