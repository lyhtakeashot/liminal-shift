"""装饰 v2：台地（可走的高处平地）+ 院子围栏 + 空房。

用法：
  python lab/_dress_v2.py            打印计划（不落盘）
  python lab/_dress_v2.py --check    落点体检（违禁 / 压田 / 门禁点）
  python lab/_dress_v2.py --selftest 空装饰跑一遍写盘器，断言两文件字节不变
  python lab/_dress_v2.py --write    剥离 v1 装饰 → 写入 v2 装饰（幂等）

台地几何（星露谷式，一格 = 32px）：
  · 顶面 polygon solid:false label:"山"：整块 footprint，玩家可站（亮黄褐）
  · 崖带 polygon solid:true label:"崖"：内退 1 格、厚 2 格的一圈；
    单侧留一个 4 格缺口当坡道，缺口两侧各 1 格「坡肩」
  · 南沿岩面：再压一层更暗 polygon 在南崖带上（不改宽度）
  · 顶面南缘：1 格亮线，骗高度
"""
import json
import os
import sys

sys.path.insert(0, "lab")
import _dress_verify as V
import _dress_v1 as V1

TILE, GW, GH = V.TILE, V.GW, V.GH
FRAMES_PATH = V.FRAMES_PATH
HOUSES_PATH = V.HOUSES_PATH
ROOT = V.ROOT

# ---------------------------------------------------------------- 配色
C_TOP = "#8f8365"        # 台地顶面：比宅基地亮、偏黄褐（高处晒得干）
C_RIM = "#c8b98c"        # 顶面南缘 1 格亮线
C_CLIFF = "#4a443a"      # 崖带（岩）——圈顶的暗边
C_ROCK = "#5f5648"       # 南沿岩面：比崖带亮一档，读作「被晒到的岩壁」
C_SHOULDER = "#9d9276"   # 坡肩
C_SHADOW = "#201c1466"   # 落影（8 位 hex 带 alpha；solid:false，纯视觉）
C_SHOULDER = "#9d9276"   # 坡肩
C_FENCE = "#6b5a44"      # 围栏（沿用 v1）

# ---------------------------------------------------------------- 摆位
# 东岭台地：全图唯一一个「零冲突」空窗（gx109..138 / gy22..37）里，见 _v2_scan.py
PLATEAUS = [
    dict(name="东岭台地", x0=110, y0=23, x1=133, y1=36, ramp=("E", 28, 31)),
]

# 主路北侧的院子排（gy39..45 是五帧都空、且零田块的一整条约 43 格宽的空地）
YARDS = [
    dict(id="empty_e1", name="东街 · 门锁着（一）", x0=96, y0=39, x1=107, y1=45),
    dict(id="empty_e2", name="东街 · 门锁着（二）", x0=110, y0=39, x1=121, y1=45),
    dict(id="empty_e3", name="东街 · 门锁着（三）", x0=124, y0=39, x1=135, y1=45),
]
HOUSE_W, HOUSE_H = 10, 5     # lot 格数（含两端 ⇒ [0,0,9,4]）

EMPTY_HOUSE_TEXT = ("门板上挂着一把锈锁，锁孔里塞着干土。窗子从里侧钉着木条，"
                    "缝隙里能看见空的屋子——没有桌子，没有床，连灰都落得比外头薄。"
                    "台阶边缘被雨水冲出几道浅沟，最近几年没人踩过。")


# ---------------------------------------------------------------- 形状工厂
def _px(gx0, gy0, gx1, gy1):
    return [[gx0 * TILE, gy0 * TILE], [gx1 * TILE + TILE, gy0 * TILE],
            [gx1 * TILE + TILE, gy1 * TILE + TILE], [gx0 * TILE, gy1 * TILE + TILE]]


def _poly(points, label, solid, color, note):
    return {"type": "polygon", "label": label, "solid": solid,
            "color": color, "note": note, "points": points}


def face_points(p):
    """台地顶面：北沿用 4 格一节的锯齿外凸，其余三面直边（多边形保持简单）。"""
    x0, y0, x1, y1 = p["x0"], p["y0"], p["x1"], p["y1"]
    L, T = x0 * TILE, y0 * TILE
    R, B = (x1 + 1) * TILE, (y1 + 1) * TILE
    pts = [[L, T]]
    x = L
    while x + 4 * TILE < R:
        x += 4 * TILE
        pts.append([x, T - TILE])
        pts.append([x, T])
    pts += [[R, T], [R, B], [L, B]]
    return pts


def plateau_shapes(p):
    x0, y0, x1, y1 = p["x0"], p["y0"], p["x1"], p["y1"]
    side, r0, r1 = p["ramp"]
    n = p["name"]
    out = [_poly(_px(x0, y0, x1, y1), "山", False, C_TOP, n + " · 顶面")]

    # 崖带：内退 1、厚 2
    ax0, ay0, ax1, ay1 = x0 + 1, y0 + 1, x1 - 1, y1 - 1
    out.append(_poly(_px(ax0, ay0, ax1, ay0 + 1), "崖", True, C_CLIFF, n + " · 崖带北"))
    out.append(_poly(_px(ax0, ay1 - 1, ax1, ay1), "崖", True, C_CLIFF, n + " · 崖带南"))
    out.append(_poly(_px(ax0, ay0 + 2, ax0 + 1, ay1 - 2), "崖", True, C_CLIFF, n + " · 崖带西"))

    # 东坡：缺口 r0..r1（4 格）+ 两侧各 1 格坡肩
    if side != "E":
        raise SystemExit("v2 只实现了东侧坡道")
    out.append(_poly(_px(ax1 - 1, ay0 + 2, ax1, r0 - 2), "崖", True, C_CLIFF, n + " · 崖带东上"))
    out.append(_poly(_px(ax1 - 1, r1 + 2, ax1, ay1 - 2), "崖", True, C_CLIFF, n + " · 崖带东下"))
    out.append(_poly(_px(ax1 - 1, r0 - 1, ax1, r0 - 1), "坡肩", True, C_SHOULDER, n + " · 坡肩北"))
    out.append(_poly(_px(ax1 - 1, r1 + 1, ax1, r1 + 1), "坡肩", True, C_SHOULDER, n + " · 坡肩南"))

    # 南沿岩面（叠在南崖带上，不改宽度）+ 顶面南缘亮线
    out.append(_poly(_px(ax0, ay1 - 1, ax1, ay1), "", False, C_ROCK, n + " · 南沿岩面"))
    out.append(_poly(_px(x0, y1, x1, y1), "", False, C_RIM, n + " · 南缘亮线"))
    # 落影：footprint 东南侧各外扩半格，纯视觉（不实心、不挡人），给「高出来一块」一个读法
    L, T = x0 * TILE, y0 * TILE
    R, B = (x1 + 1) * TILE, (y1 + 1) * TILE
    out.insert(0, _poly([[L + 16, T + 16], [R + 16, T + 16], [R + 16, B + 16], [L + 16, B + 16]],
                        "", False, C_SHADOW, n + " · 落影"))
    return out


def yard_shapes(y):
    """院子围栏：1 格厚一圈，南边留 2 格门。"""
    x0, y0, x1, y1 = y["x0"], y["y0"], y["x1"], y["y1"]
    mid = (x0 + x1) // 2
    gl, gr = mid - 1, mid          # 门 = 2 格
    n = y["id"]
    out = [
        _poly(_px(x0, y0, x1, y0), "围栏", True, C_FENCE, n + " · 院墙北"),
        _poly(_px(x0, y0 + 1, x0, y1 - 1), "围栏", True, C_FENCE, n + " · 院墙西"),
        _poly(_px(x1, y0 + 1, x1, y1 - 1), "围栏", True, C_FENCE, n + " · 院墙东"),
        _poly(_px(x0, y1, gl - 1, y1), "围栏", True, C_FENCE, n + " · 院墙南西"),
        _poly(_px(gr + 1, y1, x1, y1), "围栏", True, C_FENCE, n + " · 院墙南东"),
    ]
    return [s for s in out if s["points"][0][0] <= s["points"][1][0]]


def house_shape(y):
    return {"type": "house", "id": y["id"], "pos": [(y["x0"] + 1) * TILE, (y["y0"] + 1) * TILE],
            "solid": True}


def house_shell(y):
    return {
        "id": y["id"], "name": y["name"],
        "lot": [0, 0, HOUSE_W - 1, HOUSE_H - 1],
        "wings": [[0, 0, HOUSE_W, HOUSE_H]],
        "partitions": [], "doors": [], "gate": [],
        "rooms": [], "furniture": [], "clue": "",
        "story": "空房 v2：纯 shell，doors/gate 全空 ⇒ 网格 D=0/G=0，外墙闭合，玩家进不去。",
        "note": ("dress v2（台地/院子/空房）批次新增。不可进入、无 interior 场景、无家具；"
                 "热点文案讲「门锁着 / 里头是空的」。"),
    }


def house_hotspot(y):
    return {"pos": [(y["x0"] + 1 + HOUSE_W // 2) * TILE, (y["y0"] + HOUSE_H + 1) * TILE + 16],
            "title": "空房 · " + y["name"] + " · 门锁着",
            "reach": 72,
            "text": EMPTY_HOUSE_TEXT}


def all_new_shapes():
    out = []
    for p in PLATEAUS:
        out += plateau_shapes(p)
    for y in YARDS:
        out += yard_shapes(y)
        out.append(house_shape(y))
    return out


# ---------------------------------------------------------------- 体检
def check():
    doc = V.load_frames()
    # 体检要在「剥离 v1 之后」的地形上做：v1 的山/围栏/空房会被 --write 先删掉
    frames = []
    for f in doc["frames"]:
        g = dict(f)
        g["shapes"] = [s for s in f["shapes"] if not is_v1(s)]
        g["hotspots"] = [h for h in f.get("hotspots", []) if not is_v1_hotspot(h)]
        frames.append(g)
    hd = V.load_houses()
    houses = {k: v for k, v in hd.items() if not k.startswith("empty_")}
    for y in YARDS:
        houses[y["id"]] = house_shell(y)
    free, road, water, lot, field, solid = V1.build_masks(frames, houses)
    prot = V1.protected_cells(frames, houses)
    forbid = road | water | solid | prot | lot

    shapes = all_new_shapes()
    cells = V1.footprint_cells(shapes, houses)
    plat_cells = V1.footprint_cells([s for s in shapes if s.get("note", "").split(" ·")[0]
                                     in [p["name"] for p in PLATEAUS]], houses)
    fence_cells = V1.footprint_cells([s for s in shapes if s.get("label") == "围栏"], houses)
    house_cells = V1.footprint_cells([s for s in shapes if s["type"] == "house"], houses)

    def bad(bag):
        return sorted(bag & forbid)

    print("== v2 装饰实心格 ==")
    print("  合计 %d（台地崖带+坡肩 %d / 围栏 %d / 空房 %d）"
          % (len(cells), len(plat_cells), len(fence_cells), len(house_cells)))
    print("  压田块 %d 格 %s" % (len(cells & field), sorted(cells & field)[:10]))
    for k, bag in (("road", road), ("water", water), ("solid", solid), ("lot", lot), ("prot", prot)):
        hit = sorted(cells & bag)
        print("  FORBIDDEN %-6s %d %s" % (k, len(hit), hit[:10]))
    print()

    print("== 台地门禁点（格坐标）==")
    for p in PLATEAUS:
        x0, y0, x1, y1 = p["x0"], p["y0"], p["x1"], p["y1"]
        cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
        inner = [(cx + dx, cy + dy) for dx, dy in ((-4, 0), (0, 0), (4, 0), (0, -2), (0, 2))]
        cliff = [(x0 + 10, y0 + 1), (x0 + 10, y0 + 2), (x0 + 1, cy), (x0 + 2, cy), (x0 + 10, y1 - 1)]
        side, r0, r1 = p["ramp"]
        outside = (x1 + 4, (r0 + r1) // 2)
        print("  %s bbox gx%d..%d gy%d..%d" % (p["name"], x0, x1, y0, y1))
        print("    NEW-1 顶面可站 %s" % (inner,))
        print("    NEW-3 崖带挡人 %s" % (cliff,))
        print("    NEW-2 坡道 缺口 gx%d..%d gy%d..%d，外侧起点 %s，坡肩 gy%d/gy%d"
              % (x1 - 1, x1, r0, r1, outside, r0 - 1, r1 + 1))
    print()

    total_bad = len(cells & forbid) + len(cells & field)
    print("VERDICT %s" % ("OK" if total_bad == 0 else "BAD=%d" % total_bad))
    return total_bad


# ---------------------------------------------------------------- 写盘（先剥 v1 再插 v2）
def _skip_ws(t, i):
    while i < len(t) and t[i] in " \t\r\n":
        i += 1
    return i


def _skip_value(t, i):
    ch = t[i]
    if ch in "{[":
        close = "}" if ch == "{" else "]"
        depth = 0
        while i < len(t):
            c = t[i]
            if c == '"':
                i += 1
                while t[i] != '"':
                    i += 2 if t[i] == "\\" else 1
                i += 1
                continue
            if c == ch:
                depth += 1
            elif c == close:
                depth -= 1
                if depth == 0:
                    return i + 1
            i += 1
        raise SystemExit("unterminated value")
    if ch == '"':
        i += 1
        while t[i] != '"':
            i += 2 if t[i] == "\\" else 1
        return i + 1
    while i < len(t) and t[i] not in ",]} \t\r\n":
        i += 1
    return i


def element_spans(t, open_i):
    assert t[open_i] == "["
    i, out = open_i + 1, []
    while True:
        i = _skip_ws(t, i)
        if t[i] == "]":
            return out
        s = i
        i = _skip_value(t, i)
        out.append((s, i))
        i = _skip_ws(t, i)
        if t[i] == ",":
            i += 1
        elif t[i] == "]":
            return out


def is_v1(s):
    """v1 装饰的形状：带 note，或本次风格的空房 shell（id 以 empty_ 开头）。"""
    if "note" in s:
        return True
    return str(s.get("type", "")) == "house" and str(s.get("id", "")).startswith("empty_")


def is_v1_hotspot(h):
    return "门锁着" in str(h.get("title", ""))


def strip_v1(t):
    """删掉 v1 写进去的形状/hotspot（它们都带 note / 标题带「门锁着」），其余字节不动。"""
    spans = V1.parse_spans(t)
    jobs = []
    for idx in range(5):
        for key in ("shapes", "hotspots"):
            path = ("frames", idx, key)
            if path not in spans:
                continue
            o, c, cnt = spans[path]
            els = element_spans(t, o)
            drop = []
            pred = is_v1_hotspot if key == "hotspots" else is_v1
            for k, (s, e) in enumerate(els):
                obj = json.loads(t[s:e])
                if isinstance(obj, dict) and pred(obj):
                    drop.append(k)
            if not drop:
                continue
            if drop != list(range(drop[0], len(els))):
                raise SystemExit("v1 装饰不是连续尾块，拒绝删除（%s）" % (path,))
            keep_end = els[drop[0] - 1][1] if drop[0] > 0 else None
            if keep_end is None:
                raise SystemExit("整段都是 v1 装饰，拒绝删除（%s）" % (path,))
            jobs.append((keep_end, els[-1][1]))
    for a, b in sorted(jobs, reverse=True):
        t = t[:a] + t[b:]
    return t


def write_all(apply_shapes=True, apply_houses=True):
    raw_f = open(FRAMES_PATH, "rb").read()
    txt = raw_f.decode("utf-8")
    pre = json.loads(txt)

    stripped = strip_v1(txt) if apply_shapes else txt
    doc = json.loads(stripped)

    new_shapes = all_new_shapes() if apply_shapes else []
    new_hotspots = [house_hotspot(y) for y in YARDS] if apply_shapes else []

    # 幂等：几何（去掉 note）同签名就不重复插
    def sig(s):
        s2 = dict(s)
        s2.pop("note", None)
        return json.dumps(s2, ensure_ascii=False, sort_keys=True)

    spans = V1.parse_spans(stripped)
    jobs = []
    n_shapes = n_hot = 0
    for idx, f in enumerate(doc["frames"]):
        have = {sig(s) for s in f["shapes"]}
        add = [s for s in new_shapes if sig(s) not in have]
        if add:
            jobs.append((("frames", idx, "shapes"), add, 8))
            f["shapes"] = f["shapes"] + add
            n_shapes += len(add)
        haveh = {json.dumps(h, ensure_ascii=False, sort_keys=True) for h in f.get("hotspots", [])}
        addh = [h for h in new_hotspots
                if json.dumps(h, ensure_ascii=False, sort_keys=True) not in haveh]
        if addh:
            jobs.append((("frames", idx, "hotspots"), addh, 8))
            f["hotspots"] = f.get("hotspots", []) + addh
            n_hot += len(addh)

    new_txt = stripped
    for path, items, ind in sorted(jobs, key=lambda j: spans[j[0]][1], reverse=True):
        new_txt = V1.insert_into_array(new_txt, spans, path, items, ind)

    ok = json.loads(new_txt) == doc

    # houses_data：剥 empty_* 再装新的（整文件 json.dumps 可字节复现）
    raw_h = open(HOUSES_PATH, "rb").read()
    houses = json.loads(raw_h.decode("utf-8"))
    kept = [h for h in houses if not str(h["id"]).startswith("empty_")]
    removed = len(houses) - len(kept)
    have_ids = {h["id"] for h in kept}
    if not apply_houses:
        htxt, add_h = raw_h.decode("utf-8"), []
    else:
        add_h = [house_shell(y) for y in YARDS if y["id"] not in have_ids]
        final_houses = kept + add_h
        htxt = (json.dumps(final_houses, ensure_ascii=False, indent=2)
                if (add_h or removed) else raw_h.decode("utf-8"))

    print("shapes_inserted=%d hotspots_inserted=%d houses_removed=%d houses_added=%d json_ok=%s"
          % (n_shapes, n_hot, removed, len(add_h), ok))
    return new_txt, htxt, ok, n_shapes, len(add_h)


def selftest():
    raw_f = open(FRAMES_PATH, "rb").read()
    raw_h = open(HOUSES_PATH, "rb").read()
    txt, htxt, ok, _, _ = write_all(apply_shapes=False, apply_houses=False)
    same_f = txt.encode("utf-8") == raw_f
    same_h = htxt.encode("utf-8") == raw_h
    print("SELFTEST frames_byte_identical=%s houses_byte_identical=%s json_ok=%s"
          % (same_f, same_h, ok))
    return same_f and same_h


def main():
    args = sys.argv[1:]
    if "--check" in args:
        sys.exit(0 if check() == 0 else 2)
    if "--selftest" in args:
        sys.exit(0 if selftest() else 2)
    if "--write" in args:
        if not selftest():
            print("ABORT：写盘器不自洽")
            sys.exit(2)
        txt, htxt, ok, n, nh = write_all()
        if not ok:
            print("ABORT：插入后 JSON 语义校验没通过")
            sys.exit(3)
        open(FRAMES_PATH, "wb").write(txt.encode("utf-8"))
        open(HOUSES_PATH, "wb").write(htxt.encode("utf-8"))
        print("WROTE frames.json / houses_data.json")
        return
    print("== v2 计划（五帧共用同一份几何）==")
    for p in PLATEAUS:
        print("  台地 %-8s gx%d..%d gy%d..%d  %d×%d 格  %d 条形状"
              % (p["name"], p["x0"], p["x1"], p["y0"], p["y1"],
                 p["x1"] - p["x0"] + 1, p["y1"] - p["y0"] + 1, len(plateau_shapes(p))))
    for y in YARDS:
        print("  院子 %-9s gx%d..%d gy%d..%d  空房 %d×%d @ 格(%d,%d)"
              % (y["id"], y["x0"], y["x1"], y["y0"], y["y1"], HOUSE_W, HOUSE_H,
                 y["x0"] + 1, y["y0"] + 1))
    print("  合计形状 %d 条/帧" % len(all_new_shapes()))


if __name__ == "__main__":
    main()