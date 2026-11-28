# -*- coding: utf-8 -*-
"""V8 边界装饰房选址搜索（只读）。

在「五帧都空」的格子上找三栋房子（陆 20x13 / 周 12x7 / 郑 20x13）的落点：
约束（B2 + §3.3）：
  · 不压：其他房屋 lot+2、宅基地(lot)、热点±1、NPC±1、路面、田、start±1、崖、河、坝
  · 靠边：lot 的某条边到「崖/河的内缘」（=第一个非崖格）≤ 3 格
输出 lab/_v8_site_out.txt
"""
import json
import os

TILE = 32
GX, GY = 150, 112
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(name):
    with open(os.path.join(ROOT, "data", name), encoding="utf-8") as f:
        return json.load(f)


def poly_mask(pts):
    m = [[False] * GX for _ in range(GY)]
    n = len(pts)
    for cy in range(GY):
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
            a, b = xs[k], xs[k + 1]
            c0 = max(0, int(a // TILE))
            c1 = min(GX - 1, int(b // TILE))
            for cx in range(c0, c1 + 1):
                if a <= (cx + 0.5) * TILE <= b:
                    m[cy][cx] = True
    return m


def rect_cells(r):
    x0 = int(r[0] // TILE)
    y0 = int(r[1] // TILE)
    x1 = int((r[0] + r[2] - 0.001) // TILE)
    y1 = int((r[1] + r[3] - 0.001) // TILE)
    return [(cx, cy) for cy in range(y0, y1 + 1) for cx in range(x0, x1 + 1)
            if 0 <= cx < GX and 0 <= cy < GY]


def main():
    frames = load("frames.json")
    npc = load("npc.json")["npcs"]
    with open(os.path.join(ROOT, "_ref", "houses", "houses_data.json"), encoding="utf-8") as f:
        houses = {h["id"]: h for h in json.load(f)}

    # 三栋：先算每栋的边长（cell）
    SIZES = {"bnd_lu": (20, 13), "bnd_zhou": (12, 7), "bnd_zheng": (20, 13)}

    out = []
    p = out.append

    # 每帧 blocked 掩码
    per_frame = {}
    for fr in frames["frames"]:
        blocked = [[False] * GX for _ in range(GY)]
        kind = [["." for _ in range(GX)] for _ in range(GY)]

        def mark(cells, k):
            for cx, cy in cells:
                if not blocked[cy][cx]:
                    blocked[cy][cx] = True
                    kind[cy][cx] = k

        for s in fr["shapes"]:
            t = s.get("type")
            lab = s.get("label", "")
            if t == "polygon" and lab == "崖":
                m = poly_mask(s["points"])
                mark([(cx, cy) for cy in range(GY) for cx in range(GX) if m[cy][cx]], "#")
            elif t == "polygon" and lab == "河":
                m = poly_mask(s["points"])
                mark([(cx, cy) for cy in range(GY) for cx in range(GX) if m[cy][cx]], "~")
        for s in fr["shapes"]:
            t = s.get("type")
            lab = s.get("label", "")
            if lab in ("路", "路面"):
                if t == "polygon":
                    m = poly_mask(s["points"])
                    mark([(cx, cy) for cy in range(GY) for cx in range(GX) if m[cy][cx]], "r")
                elif t == "rect":
                    mark(rect_cells(s["rect"]), "r")
            elif t == "rect" and lab in ("", "田") and not s.get("road"):
                mark(rect_cells(s["rect"]), "f")
            elif t == "rect" and lab in ("坝", "院墙", "院门"):
                mark(rect_cells(s["rect"]), "w")
            elif t == "circle":
                cx0 = int((s["center"][0] - s["radius"]) // TILE)
                cx1 = int((s["center"][0] + s["radius"]) // TILE)
                cy0 = int((s["center"][1] - s["radius"]) // TILE)
                cy1 = int((s["center"][1] + s["radius"]) // TILE)
                mark([(cx, cy) for cy in range(cy0, cy1 + 1) for cx in range(cx0, cx1 + 1)
                      if 0 <= cx < GX and 0 <= cy < GY], "c")
        # 其他房屋 lot+2
        house_cells = set()
        for s in fr["shapes"]:
            if s.get("type") != "house":
                continue
            hd = houses.get(s["id"])
            if not hd:
                continue
            lot = hd["lot"]
            w = lot[2] - lot[0] + 1
            h = lot[3] - lot[1] + 1
            c0 = int(s["pos"][0] // TILE)
            r0 = int(s["pos"][1] // TILE)
            for cy in range(r0 - 2, r0 + h + 2):
                for cx in range(c0 - 2, c0 + w + 2):
                    if 0 <= cx < GX and 0 <= cy < GY:
                        blocked[cy][cx] = True
                        if kind[cy][cx] == ".":
                            kind[cy][cx] = "H"
                        house_cells.add((cx, cy))
        # 热点 ±1（v7 三条要撤掉，不算）
        for h in fr.get("hotspots", []):
            if "院门" in str(h.get("title", "")):
                continue
            hx = int(h["pos"][0] // TILE)
            hy = int(h["pos"][1] // TILE)
            for cy in range(hy - 1, hy + 2):
                for cx in range(hx - 1, hx + 2):
                    if 0 <= cx < GX and 0 <= cy < GY:
                        blocked[cy][cx] = True
                        if kind[cy][cx] == ".":
                            kind[cy][cx] = "o"
        for n in npc:
            if n["frame"] != fr["id"]:
                continue
            nx = int(n["pos"][0] // TILE)
            ny = int(n["pos"][1] // TILE)
            for cy in range(ny - 1, ny + 2):
                for cx in range(nx - 1, nx + 2):
                    if 0 <= cx < GX and 0 <= cy < GY:
                        blocked[cy][cx] = True
                        if kind[cy][cx] == ".":
                            kind[cy][cx] = "n"
        sx = int(frames["start_pos"][0] // TILE)
        sy = int(frames["start_pos"][1] // TILE)
        for cy in range(sy - 1, sy + 2):
            for cx in range(sx - 1, sx + 2):
                if 0 <= cx < GX and 0 <= cy < GY:
                    blocked[cy][cx] = True
                    if kind[cy][cx] == ".":
                        kind[cy][cx] = "S"
        per_frame[fr["id"]] = (blocked, kind)

    # 五帧并集
    blocked = [[False] * GX for _ in range(GY)]
    for fid, (b, k) in per_frame.items():
        for cy in range(GY):
            for cx in range(GX):
                if b[cy][cx]:
                    blocked[cy][cx] = True

    # 崖内缘距离：到最近的 '#/~' 格（4 邻域 BFS）
    from collections import deque
    dist = [[10 ** 6] * GX for _ in range(GY)]
    q = deque()
    for cy in range(GY):
        for cx in range(GX):
            if blocked[cy][cx]:
                # 只有崖/河/坝 才算「边缘」
                pass
    cliff = [[False] * GX for _ in range(GY)]
    for fid, (b, k) in per_frame.items():
        for cy in range(GY):
            for cx in range(GX):
                if k[cy][cx] in ("#", "~"):
                    cliff[cy][cx] = True
    for cy in range(GY):
        for cx in range(GX):
            if cliff[cy][cx]:
                dist[cy][cx] = 0
                q.append((cx, cy))
    while q:
        cx, cy = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = cx + dx, cy + dy
            if 0 <= nx < GX and 0 <= ny < GY and dist[ny][nx] > dist[cy][cx] + 1:
                dist[ny][nx] = dist[cy][cx] + 1
                q.append((nx, ny))

    def fits(cx, cy, w, h):
        for yy in range(cy, cy + h):
            for xx in range(cx, cx + w):
                if not (0 <= xx < GX and 0 <= yy < GY):
                    return False
                if blocked[yy][xx]:
                    return False
        return True

    def edge_dist(cx, cy, w, h):
        """lot 四条边上各格到崖的最小距离（取最小 = 最近的那条边）"""
        best = 10 ** 6
        for xx in range(cx, cx + w):
            best = min(best, dist[cy][xx], dist[cy + h - 1][xx])
        for yy in range(cy, cy + h):
            best = min(best, dist[yy][cx], dist[yy][cx + w - 1])
        return best

    for hid, (w, h) in SIZES.items():
        p("===== %s %dx%d cells (%.0fx%.0f px) =====" % (hid, w, h, w * TILE, h * TILE))
        cands = []
        for cy in range(GY - h + 1):
            for cx in range(GX - w + 1):
                if not fits(cx, cy, w, h):
                    continue
                ed = edge_dist(cx, cy, w, h)
                if ed <= 3:
                    cands.append((ed, cx, cy))
        p("  候选数 = %d" % len(cands))
        cands.sort()
        for ed, cx, cy in cands[:60]:
            p("   d_cliff=%d  cell=(%d,%d)  px=(%d,%d)  lot 到 0/x4800/y3600 的最小格距=%d"
              % (ed, cx, cy, cx * TILE, cy * TILE,
                 min(cx, GX - 1 - (cx + w - 1), cy, GY - 1 - (cy + h - 1))))
        p("")

    # 空闲区域提示：打印 blocked=False 且 dist<=6 的连通簇 bbox
    free = [[(not blocked[cy][cx]) for cx in range(GX)] for cy in range(GY)]
    seen = [[False] * GX for _ in range(GY)]
    p("===== 靠边 (dist<=6) 的空地连通簇（>=6 格面积） =====")
    for cy in range(GY):
        for cx in range(GX):
            if not free[cy][cx] or seen[cy][cx] or dist[cy][cx] > 6:
                continue
            q2 = deque([(cx, cy)])
            seen[cy][cx] = True
            cells = []
            while q2:
                x0, y0 = q2.popleft()
                cells.append((x0, y0))
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x0 + dx, y0 + dy
                    if 0 <= nx < GX and 0 <= ny < GY and free[ny][nx] and not seen[ny][nx]:
                        seen[ny][nx] = True
                        q2.append((nx, ny))
            if len(cells) >= 6:
                xs = [c[0] for c in cells]
                ys = [c[1] for c in cells]
                p("  area=%d  cell bbox=(%d,%d)-(%d,%d)  px=(%d,%d)-(%d,%d)"
                  % (len(cells), min(xs), min(ys), max(xs), max(ys),
                     min(xs) * TILE, min(ys) * TILE, (max(xs) + 1) * TILE, (max(ys) + 1) * TILE))
    p("")
    p("注：dist = 到崖/河格的距离（格）。0 = 紧贴山体。")
    with open(os.path.join(ROOT, "lab", "_v8_site_out.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(out))


if __name__ == "__main__":
    main()