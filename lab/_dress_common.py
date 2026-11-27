"""五帧叠合用地表：找出「五帧都空着、且不压路/田/宅基地」的格子。

用法: python lab/_dress_common.py [x0 x1 y0 y1]
输出 lab/_dress_common.txt：
  .  五帧都可站 + 不压任何一帧的路/田/宅基地/实心
  R  任一帧是路
  F  任一帧是田
  L  任一帧落在房屋 lot 内
  #  任一帧实心（含房屋墙）
  ~  任一帧是河/坝
  x  其它（例如五帧都可站但被保护圈占掉）
"""
import json, sys, os
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _dress_verify import (load_frames, load_houses, solid_rects_of_frame,
                           is_free, TILE, GW, GH)

TILE = 32


def cell_center(gx, gy):
    return (gx * TILE + TILE / 2.0, gy * TILE + TILE / 2.0)


def main():
    frames = load_frames()["frames"]
    houses = load_houses()
    ids = [f["id"] for f in frames]
    # 每帧的自由表 + 各类占用表
    free = {}
    road = set()
    field = set()
    lot = set()
    solid = set()
    water = set()
    for f in frames:
        rects = solid_rects_of_frame(f, houses)
        fm = []
        for gy in range(GH):
            row = []
            for gx in range(GW):
                px, py = cell_center(gx, gy)
                row.append(is_free(rects, px, py))
            fm.append(row)
        free[f["id"]] = fm
        for s in f["shapes"]:
            t = s.get("type")
            lab = s.get("label") or ""
            if t == "rect" and s.get("road"):
                x, y, w, h = s["rect"]
                for gy in range(int(y // TILE), int((y + h - 1) // TILE) + 1):
                    for gx in range(int(x // TILE), int((x + w - 1) // TILE) + 1):
                        road.add((gx, gy))
            elif t == "rect" and s.get("solid") is False and not lab:
                x, y, w, h = s["rect"]
                for gy in range(int(y // TILE), int((y + h - 1) // TILE) + 1):
                    for gx in range(int(x // TILE), int((x + w - 1) // TILE) + 1):
                        field.add((gx, gy))
            elif t == "polygon" and "路" in lab:
                pts = s["points"]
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
                            road.add((gx, gy))
            elif t == "house":
                hd = houses[s["id"]]
                lx, ly, lw, lh = hd["lot"]
                px, py = s["pos"]
                bx, by = int(px // TILE + lx), int(py // TILE + ly)
                for gy in range(by, by + int(lh)):
                    for gx in range(bx, bx + int(lw)):
                        lot.add((gx, gy))
            elif t == "polygon" and lab in ("河",):
                pts_w = s["points"]
                ylo = min(p[1] for p in pts_w); yhi = max(p[1] for p in pts_w)
                for gy in range(GH):
                    cy = gy * TILE + TILE / 2.0
                    if not (ylo <= cy <= yhi):
                        continue
                    for gx in range(GW):
                        cx = gx * TILE + TILE / 2.0
                        inside = False
                        nw = len(pts_w)
                        for i in range(nw):
                            x1, y1 = pts_w[i]
                            x2, y2 = pts_w[(i + 1) % nw]
                            if (y1 > cy) != (y2 > cy):
                                xx = x1 + (cy - y1) * (x2 - x1) / (y2 - y1)
                                if cx < xx:
                                    inside = not inside
                        if inside:
                            water.add((gx, gy))
        # 实心格：按 probe 反推
        for gy in range(GH):
            for gx in range(GW):
                if not free[f["id"]][gy][gx]:
                    solid.add((gx, gy))

    rows = []
    stats = {}
    for gy in range(GH):
        line = []
        for gx in range(GW):
            c = (gx, gy)
            if c in water:
                ch = "~"
            elif c in solid:
                ch = "#"
            elif c in road:
                ch = "R"
            elif c in lot:
                ch = "L"
            elif c in field:
                ch = "F"
            elif all(free[i][gy][gx] for i in ids):
                ch = "."
            else:
                ch = "x"
            stats[ch] = stats.get(ch, 0) + 1
            line.append(ch)
        rows.append("".join(line))
    out = "\n".join("%3d %s" % (gy, r) for gy, r in enumerate(rows))
    hdr = "    " + "".join(str((i // 10) % 10) for i in range(GW))
    hdr2 = "    " + "".join(str(i % 10) for i in range(GW))
    open("lab/_dress_common.txt", "w", encoding="utf-8").write(
        hdr + "\n" + hdr2 + "\n" + out + "\n\nstats " + json.dumps(stats, ensure_ascii=False) + "\n")
    if len(sys.argv) >= 5:
        x0, x1, y0, y1 = (int(v) for v in sys.argv[1:5])
        for gy in range(y0, y1 + 1):
            print("%3d %s" % (gy, rows[gy][x0:x1 + 1]))
    print("stats", json.dumps(stats, ensure_ascii=False))


if __name__ == "__main__":
    main()