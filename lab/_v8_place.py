# -*- coding: utf-8 -*-
"""V8 边界装饰房选址分析（只读）：把五帧的占位情况栅格化成 ASCII 图，
并给出「边界 3 格内、五帧都空」的候选位。

用法：python lab/_v8_place.py [--map]
输出：lab/_v8_place_out.txt（UTF-8）
"""
import json
import sys

TILE = 32.0
W = 4800.0
H = 3600.0
GX = int(W / TILE)   # 150
GY = int(H / TILE)   # 112 (112.5)

HERE = __file__.rsplit("\\", 1)[0].rsplit("/", 1)[0]
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(name):
    with open(os.path.join(ROOT, "data", name), encoding="utf-8") as f:
        return json.load(f)


def poly_mask(pts, gx=GX, gy=GY):
    """cell 中心落在多边形内 → True"""
    mask = [[False] * gx for _ in range(gy)]
    n = len(pts)
    for cy in range(gy):
        py = (cy + 0.5) * TILE
        xs = []
        for i in range(n):
            x1, y1 = pts[i][0], pts[i][1]
            x2, y2 = pts[(i + 1) % n][0], pts[(i + 1) % n][1]
            if (y1 <= py < y2) or (y2 <= py < y1):
                t = (py - y1) / (y2 - y1)
                xs.append(x1 + (x2 - x1) * t)
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            c0 = int(xs[k] / TILE)
            c1 = int(xs[k + 1] / TILE)
            for cx in range(max(0, c0), min(gx - 1, c1) + 1):
                cxm = (cx + 0.5) * TILE
                if xs[k] <= cxm <= xs[k + 1]:
                    mask[cy][cx] = True
    return mask


def rect_cells(r, gx=GX, gy=GY):
    x0 = int(r[0] / TILE)
    y0 = int(r[1] / TILE)
    x1 = int((r[0] + r[2] - 1) / TILE)
    y1 = int((r[1] + r[3] - 1) / TILE)
    out = []
    for cy in range(max(0, y0), min(gy - 1, y1) + 1):
        for cx in range(max(0, x0), min(gx - 1, x1) + 1):
            out.append((cx, cy))
    return out


def main():
    frames = load("frames.json")
    npc = load("npc.json")["npcs"]
    houses = {}
    with open(os.path.join(ROOT, "_ref", "houses", "houses_data.json"), encoding="utf-8") as f:
        for h in json.load(f):
            houses[h["id"]] = h

    out = []
    p = out.append
    p("W=%dx%d cells=%dx%d" % (W, H, GX, GY))
    p("start_pos=%s start_frame=%s" % (frames["start_pos"], frames["start_frame"]))

    maps = {}
    for fr in frames["frames"]:
        g = [["." for _ in range(GX)] for _ in range(GY)]
        # 1 崖
        for s in fr["shapes"]:
            if s.get("type") == "polygon" and s.get("label") == "崖":
                m = poly_mask(s["points"])
                for cy in range(GY):
                    for cx in range(GX):
                        if m[cy][cx]:
                            g[cy][cx] = "#"
        # 2 河
        for s in fr["shapes"]:
            if s.get("type") == "polygon" and s.get("label") == "河":
                m = poly_mask(s["points"])
                for cy in range(GY):
                    for cx in range(GX):
                        if m[cy][cx] and g[cy][cx] == ".":
                            g[cy][cx] = "~"
        # 3 路（polygon 与 rect 两种）
        for s in fr["shapes"]:
            if s.get("label") in ("路", "路面"):
                if s.get("type") == "polygon":
                    m = poly_mask(s["points"])
                    for cy in range(GY):
                        for cx in range(GX):
                            if m[cy][cx] and g[cy][cx] == ".":
                                g[cy][cx] = "r"
                elif s.get("type") == "rect":
                    for cx, cy in rect_cells(s["rect"]):
                        if g[cy][cx] == ".":
                            g[cy][cx] = "r"
        # 4 田 / 坝 / 院墙 / 院门
        for s in fr["shapes"]:
            if s.get("type") == "rect" and s.get("label") in ("", "田") and not s.get("road"):
                for cx, cy in rect_cells(s["rect"]):
                    if g[cy][cx] == ".":
                        g[cy][cx] = "f"
            if s.get("type") == "rect" and s.get("label") in ("坝", "院墙", "院门"):
                for cx, cy in rect_cells(s["rect"]):
                    if g[cy][cx] in (".",):
                        g[cy][cx] = "w"
        # 5 房子 lot+2
        for s in fr["shapes"]:
            if s.get("type") != "house":
                continue
            hd = houses.get(s.get("id", ""))
            if not hd:
                continue
            pos = s["pos"]
            lot = hd["lot"]
            r = [pos[0], pos[1], (lot[2] - lot[0] + 1) * TILE, (lot[3] - lot[1] + 1) * TILE]
            x0 = int(r[0] / TILE) - 2
            y0 = int(r[1] / TILE) - 2
            x1 = int((r[0] + r[2] - 1) / TILE) + 2
            y1 = int((r[1] + r[3] - 1) / TILE) + 2
            for cy in range(max(0, y0), min(GY - 1, y1) + 1):
                for cx in range(max(0, x0), min(GX - 1, x1) + 1):
                    if g[cy][cx] in (".", "f"):
                        g[cy][cx] = "H" if (x0 + 2 <= cx <= x1 - 2 and y0 + 2 <= cy <= y1 - 2) else "h"
        # 6 树/井 圆
        for s in fr["shapes"]:
            if s.get("type") == "circle":
                cx0 = int((s["center"][0] - s["radius"]) / TILE)
                cx1 = int((s["center"][0] + s["radius"]) / TILE)
                cy0 = int((s["center"][1] - s["radius"]) / TILE)
                cy1 = int((s["center"][1] + s["radius"]) / TILE)
                for cy in range(max(0, cy0), min(GY - 1, cy1) + 1):
                    for cx in range(max(0, cx0), min(GX - 1, cx1) + 1):
                        if g[cy][cx] == ".":
                            g[cy][cx] = "c"
        # 7 热点 ±1
        allhs = list(fr.get("hotspots", []))
        for s in fr["shapes"]:
            if s.get("type") == "house":
                hd = houses.get(s.get("id", ""))
                if not hd:
                    continue
                pos = s["pos"]
                for r in hd.get("rooms", []):
                    pass
        for h in allhs:
            hx = int(h["pos"][0] / TILE)
            hy = int(h["pos"][1] / TILE)
            for cy in range(hy - 1, hy + 2):
                for cx in range(hx - 1, hx + 2):
                    if 0 <= cx < GX and 0 <= cy < GY and g[cy][cx] == ".":
                        g[cy][cx] = "o"
        # 8 NPC ±1
        for n in npc:
            if n["frame"] != fr["id"]:
                continue
            nx = int(n["pos"][0] / TILE)
            ny = int(n["pos"][1] / TILE)
            for cy in range(ny - 1, ny + 2):
                for cx in range(nx - 1, nx + 2):
                    if 0 <= cx < GX and 0 <= cy < GY and g[cy][cx] == ".":
                        g[cy][cx] = "n"
        # 9 start
        sx = int(frames["start_pos"][0] / TILE)
        sy = int(frames["start_pos"][1] / TILE)
        for cy in range(sy - 1, sy + 2):
            for cx in range(sx - 1, sx + 2):
                if 0 <= cx < GX and 0 <= cy < GY:
                    g[cy][cx] = "S"
        maps[fr["id"]] = g

    # 五帧并集（任何一个非 '.' 即占用）
    occ = [["." for _ in range(GX)] for _ in range(GY)]
    for fid, g in maps.items():
        for cy in range(GY):
            for cx in range(GX):
                if g[cy][cx] != ".":
                    if occ[cy][cx] == ".":
                        occ[cy][cx] = g[cy][cx]
                    elif occ[cy][cx] != g[cy][cx]:
                        occ[cy][cx] = "*"

    p("\n===== 五帧并集 ASCII（列=格 x，行=格 y；* = 帧间种类不同）=====")
    hdr = "     " + "".join(str((c // 10) % 10) for c in range(GX))
    p(hdr)
    hdr2 = "     " + "".join(str(c % 10) for c in range(GX))
    p(hdr2)
    for cy in range(GY):
        p("%3d  " % cy + "".join(occ[cy]))
    p("\nlegend: . 空 / # 崖 / ~ 河 / r 路 / f 田 / w 坝·院墙 / H 房屋lot / h lot+2 / c 树井 / o 热点±1 / n NPC±1 / S 起点 / * 帧间不一致")

    p("\n===== 每帧独有统计 =====")
    for fid, g in maps.items():
        cnt = {}
        for row in g:
            for ch in row:
                cnt[ch] = cnt.get(ch, 0) + 1
        p("%s %s" % (fid, sorted(cnt.items())))

    # 候选：五帧并集里为 '.'，且距地图边界 ≤3 格
    p("\n===== 边界 3 格内、五帧并集为空的格 =====")
    cand = []
    for cy in range(GY):
        for cx in range(GX):
            if occ[cy][cx] != ".":
                continue
            d = min(cx, GX - 1 - cx, cy, GY - 1 - cy)
            if d <= 3:
                cand.append((cx, cy))
    p("count=%d" % len(cand))
    if cand:
        p("x range %d..%d  y range %d..%d" % (
            min(c[0] for c in cand), max(c[0] for c in cand),
            min(c[1] for c in cand), max(c[1] for c in cand)))
        for cy in range(GY):
            xs = [c[0] for c in cand if c[1] == cy]
            if xs:
                p("  y=%d (px %d) x=%s" % (cy, cy * 32, xs))

    with open(os.path.join(ROOT, "lab", "_v8_place_out.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(out))


if __name__ == "__main__":
    main()