# -*- coding: utf-8 -*-
"""V8: 打印指定区域的五帧并集占用 ASCII（带 x/y 标尺，便于手选落点）。
用法: python lab/_v8_zoom.py x0 x1 y0 y1 [more regions...]
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("v8site", os.path.join(HERE, "_v8_site.py"))
site = importlib.util.module_from_spec(spec)
spec.loader.exec_module(site)


def build():
    import json
    frames = site.load("frames.json")
    npc = site.load("npc.json")["npcs"]
    with open(os.path.join(site.ROOT, "_ref", "houses", "houses_data.json"), encoding="utf-8") as f:
        houses = {h["id"]: h for h in json.load(f)}
    blocked = [[False] * site.GX for _ in range(site.GY)]
    kind = [["." for _ in range(site.GX)] for _ in range(site.GY)]
    conflict = [[False] * site.GX for _ in range(site.GY)]
    for fr in frames["frames"]:
        per = [["." for _ in range(site.GX)] for _ in range(site.GY)]

        def mark(cells, k):
            for cx, cy in cells:
                if 0 <= cx < site.GX and 0 <= cy < site.GY:
                    if per[cy][cx] == "." or per[cy][cx] == k:
                        per[cy][cx] = k
                    else:
                        per[cy][cx] = "X"
        for s in fr["shapes"]:
            t, lab = s.get("type"), s.get("label", "")
            if t == "polygon" and lab in ("崖", "河"):
                m = site.poly_mask(s["points"])
                mark([(cx, cy) for cy in range(site.GY) for cx in range(site.GX) if m[cy][cx]],
                     "#" if lab == "崖" else "~")
        for s in fr["shapes"]:
            t, lab = s.get("type"), s.get("label", "")
            if lab in ("路", "路面"):
                if t == "polygon":
                    m = site.poly_mask(s["points"])
                    mark([(cx, cy) for cy in range(site.GY) for cx in range(site.GX) if m[cy][cx]], "r")
                elif t == "rect":
                    mark(site.rect_cells(s["rect"]), "r")
            elif t == "rect" and lab in ("", "田") and not s.get("road"):
                mark(site.rect_cells(s["rect"]), "f")
            elif t == "rect" and lab in ("坝", "院墙", "院门"):
                mark(site.rect_cells(s["rect"]), "w")
            elif t == "circle":
                cx0 = int((s["center"][0] - s["radius"]) // 32)
                cx1 = int((s["center"][0] + s["radius"]) // 32)
                cy0 = int((s["center"][1] - s["radius"]) // 32)
                cy1 = int((s["center"][1] + s["radius"]) // 32)
                mark([(cx, cy) for cy in range(cy0, cy1 + 1) for cx in range(cx0, cx1 + 1)], "c")
        for s in fr["shapes"]:
            if s.get("type") != "house":
                continue
            hd = houses.get(s["id"])
            if not hd:
                continue
            lot = hd["lot"]
            w, h = lot[2] - lot[0] + 1, lot[3] - lot[1] + 1
            c0, r0 = int(s["pos"][0] // 32), int(s["pos"][1] // 32)
            for cy in range(r0 - 2, r0 + h + 2):
                for cx in range(c0 - 2, c0 + w + 2):
                    mark([(cx, cy)], "H")
        for h in fr.get("hotspots", []):
            if "院门" in str(h.get("title", "")):
                continue
            hx, hy = int(h["pos"][0] // 32), int(h["pos"][1] // 32)
            for cy in range(hy - 1, hy + 2):
                for cx in range(hx - 1, hx + 2):
                    mark([(cx, cy)], "o")
        for n in npc:
            if n["frame"] != fr["id"]:
                continue
            nx, ny = int(n["pos"][0] // 32), int(n["pos"][1] // 32)
            for cy in range(ny - 1, ny + 2):
                for cx in range(nx - 1, nx + 2):
                    mark([(cx, cy)], "n")
        sx, sy = int(frames["start_pos"][0] // 32), int(frames["start_pos"][1] // 32)
        for cy in range(sy - 1, sy + 2):
            for cx in range(sx - 1, sx + 2):
                mark([(cx, cy)], "S")
        for cy in range(site.GY):
            for cx in range(site.GX):
                k = per[cy][cx]
                if k == "X":
                    conflict[cy][cx] = True
                    k = kind[cy][cx][0] if kind[cy][cx] != "." else "X"
                if k != ".":
                    blocked[cy][cx] = True
                    if kind[cy][cx] in (".", "X") or k == "X":
                        kind[cy][cx] = k
    return blocked, kind, conflict


def main():
    blocked, kind, conflict = build()
    args = [int(a) for a in sys.argv[1:]]
    regions = [args[i:i + 4] for i in range(0, len(args) - 3, 4)] or [(0, 149, 0, 111)]
    out = []
    for (x0, x1, y0, y1) in regions:
        x0 = max(0, min(x0, site.GX - 1))
        x1 = max(0, min(x1, site.GX - 1))
        y0 = max(0, min(y0, site.GY - 1))
        y1 = max(0, min(y1, site.GY - 1))
        out.append("=== region x %d..%d  y %d..%d  (px %d..%d, %d..%d)" %
                   (x0, x1, y0, y1, x0 * 32, x1 * 32, y0 * 32, y1 * 32))
        out.append("       " + "".join(str(c // 10 % 10) for c in range(x0, x1 + 1)))
        out.append("       " + "".join(str(c % 10) for c in range(x0, x1 + 1)))
        for cy in range(y0, y1 + 1):
            row = "".join(kind[cy][cx] if blocked[cy][cx] else "." for cx in range(x0, x1 + 1))
            out.append("%4d %d %s" % (cy, cy * 32, row))
        out.append("")
    out.append("legend: . 空 / # 崖 / ~ 河 / r 路 / f 田 / w 坝院墙 / H 房屋lot+2 / c 树井 / o 热点±1 / n NPC±1 / S 起点 / X 帧间不一致")
    with open(os.path.join(HERE, "_v8_zoom_out.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    print("ok")


if __name__ == "__main__":
    main()