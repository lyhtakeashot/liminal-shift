# -*- coding: utf-8 -*-
"""N2 · NPC 站位求解器（确定性，无随机）。

依据 docs/PROMPT-npc-exec.md §4.4：
  1. 候选点 = 每栋 type=="house" 的 pos 南侧：
     (hx + k*32, hy + 房屋高 + 32)，k ∈ {-3..3}
     —— 「房屋高」取 lot 的格高（lot=[x0,y0,x1,y1] 含两端）：
        (y1 - y0 + 1) * 32。因此候选行 = lot 南边界再往南 1 格。
  2. 与任意 solid:true 的 rect / polygon / circle 相交（半径 14 的圆）→ 丢；
     polygon 与 frame_data.gd 同口径：16px 扫描线切成矩形再判。
  3. 落在 road:true 的 rect 内 → 丢；（不挡主路）
  4. 与任意 hotspot（与 FrameData.hotspots 同口径：frames.json 手写 + 房屋 clue 家具）距离 < 64 → 丢；
  5. 与已选点距离 < 96 → 丢；
  6. 按 (房屋 id 字典序, k) 取前 N 条（N = 该帧人物数；a2_1951 是 4 个，其余 2 个）。
     凑不够 N 点时**不放宽任何过滤**，把「凑到几个」写进 PROBLEM 行。

用法：
  python lab/_npc_place.py            # 只打印求解过程与站位表（不写盘）
  python lab/_npc_place.py --write    # 写 data/npc.json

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


def solve_frame(frame, houses, need=2):
    solids = frame_solids(frame, houses)
    roads = []
    for s in frame.get("shapes", []):
        if s.get("type") == "rect" and bool(s.get("road", False)):
            r = s.get("rect", [0, 0, 0, 0])
            roads.append((float(r[0]), float(r[1]), float(r[2]), float(r[3])))
    hots = frame_hotspots(frame, houses, int(frame.get("year", 0)))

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
            cands.append({
                "house": sid,
                "k": k,
                "x": hx + k * TILE,
                "y": base_y,
            })
    cands.sort(key=lambda c: (c["house"], c["k"]))

    detail = []
    keep = []
    for c in cands:
        cx, cy = c["x"], c["y"]
        reason = ""
        hit = [r for r in solids if circle_hits_rect(cx, cy, r)]
        if hit:
            reason = "solid"
        elif any(in_rect(cx, cy, r) for r in roads):
            reason = "road"
        elif any((cx - hx) ** 2 + (cy - hy) ** 2 < HOTSPOT_CLEAR ** 2 for hx, hy in hots):
            reason = "hotspot"
        elif any((cx - p["x"]) ** 2 + (cy - p["y"]) ** 2 < NPC_GAP ** 2 for p in keep):
            reason = "near_npc"
        detail.append((c, reason))
        if not reason:
            keep.append(c)
            if len(keep) >= need:
                break

    return keep, detail


def facings_of(pts):
    """两人一组相对而立：甲朝向指向乙的水平方向；同 x 取 left（确定性兜底），乙取反。

    单数尾（理论上不会出现）→ 落单那个朝 left。
    """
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


def main(argv):
    with open(FRAMES_PATH, encoding="utf-8") as f:
        frames_doc = json.load(f)
    with open(HOUSES_PATH, encoding="utf-8") as f:
        houses = {h["id"]: h for h in json.load(f)}

    frames = {f["id"]: f for f in frames_doc["frames"]}
    npcs = []
    table = []
    problems = []

    for fid, ids in FRAME_NPCS.items():
        frame = frames[fid]
        keep, detail = solve_frame(frame, houses, need=len(ids))
        if len(keep) < len(ids):
            # 不放宽过滤：凑不够就报数（缺几个、当前能凑到几个），由总策划裁定
            problems.append("%s 需要 %d 个点，只解出 %d 个" % (fid, len(ids), len(keep)))
        if not keep:
            continue
        fcg_list = facings_of(keep)
        for i, nid in enumerate(ids[:len(keep)]):
            c, fcg = keep[i], fcg_list[i]
            pos = [int(c["x"]), int(c["y"])]
            assert pos[0] % 32 == 0 and pos[1] % 32 == 0, "坐标不是 32 的倍数：%s" % pos
            npcs.append({
                "frame": fid,
                "id": nid,
                "pos": pos,
                "facing": fcg,
            })
            table.append({
                "frame": fid, "id": nid, "pos": pos, "facing": fcg,
                "house": c["house"], "k": c["k"],
                "grid": [pos[0] // 32, pos[1] // 32],
            })

    print("NPC_PLACE frames=%d npcs=%d problems=%d" % (len(FRAME_NPCS), len(npcs), len(problems)))
    for p in problems:
        print("PROBLEM %s" % p)
    print("")
    print("%-9s %-3s %-14s %-11s %-6s %-3s %s" % ("frame", "id", "pos(px)", "pos(格)", "facing", "k", "house"))
    for r in table:
        print("%-9s %-3s %-14s %-11s %-6s %-3d %s" % (
            r["frame"], r["id"], str(tuple(r["pos"])),
            str(tuple(r["grid"])), r["facing"], r["k"], r["house"]))

    print("")
    print("-- 候选淘汰明细（每帧前 12 条，solid/road/hotspot/near_npc = 丢弃原因）--")
    for fid in FRAME_NPCS:
        keep, detail = solve_frame(frames[fid], houses, need=len(FRAME_NPCS[fid]))
        for c, reason in detail[:12]:
            print("  %s %-9s k=%+d pos=(%d,%d) %s" % (
                fid, c["house"], c["k"], int(c["x"]), int(c["y"]),
                ("KEEP" if not reason else "DROP:" + reason)))

    if "--write" in argv:
        doc = {
            "_note": "NPC 站位表。frame 用 frames.json 的 frame id；pos 是脚底中心像素坐标"
                     "（与 player_pos 同口径）；facing 取 left/right。"
                     "坐标由 lab/_npc_place.py 按 PROMPT-npc-exec.md §4.4 确定性生成，勿手改。",
            "npcs": npcs,
        }
        # 手排格式：一条 NPC 一行，pos 保持 [x, y] 紧凑写法（与任务书 §4.1 样例同形）
        lines = ["{", '  "_note": %s,' % json.dumps(doc["_note"], ensure_ascii=False), '  "npcs": [']
        for i, n in enumerate(doc["npcs"]):
            comma = "," if i + 1 < len(doc["npcs"]) else ""
            lines.append("    " + json.dumps(n, ensure_ascii=False) + comma)
        lines.append("  ]")
        lines.append("}")
        with open(OUT_PATH, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(lines) + "\n")
        print("")
        print("WROTE %s (%d bytes)" % (OUT_PATH, os.path.getsize(OUT_PATH)))
    else:
        print("")
        print("DRY_RUN (加 --write 才写 data/npc.json)")

    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
