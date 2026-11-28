import json, sys
sys.stdout.reconfigure(encoding="utf-8")
S = 32
d = json.load(open("data/frames.json", encoding="utf-8"))
GW, GH = 150, 112

def poly_cells(pts):
    """rasterize polygon to cells (cell = 32px, sample center)"""
    ys = [p[1] // S for p in pts]
    cells = set()
    for gy in range(min(ys), max(ys) + 1):
        y = gy * S + 16
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        if len(xs) >= 2:
            for gx in range(int(min(xs) // S), int(max(xs) // S) + 1):
                cells.add((gx, gy))
    return cells

def rect_cells(r):
    x, y, w, h = r
    out = set()
    for gy in range(y // S, (y + h - 1) // S + 1):
        for gx in range(x // S, (x + w - 1) // S + 1):
            out.add((gx, gy))
    return out

def frame_map(fr):
    m = {}
    def put(cells, ch):
        for c in cells:
            if c[0] < 0 or c[1] < 0 or c[0] >= GW or c[1] >= GH:
                continue
            m[c] = ch
    for s in fr["shapes"]:
        t = s.get("type")
        lb = s.get("label", "")
        if t == "polygon":
            if lb in ("崖", "隧道"):
                put(poly_cells(s["points"]), "M")
            elif lb == "河":
                put(poly_cells(s["points"]), "~")
            elif lb == "路":
                put(poly_cells(s["points"]), "r")
            elif lb == "岛":
                put(poly_cells(s["points"]), "i")
        elif t is None:
            put(poly_cells(s["points"]), "M")
        elif t == "rect":
            if lb == "路":
                put(rect_cells(s["rect"]), "r")
            elif lb == "坝":
                put(rect_cells(s["rect"]), "D")
            elif lb == "":
                put(rect_cells(s["rect"]), "F")
        elif t == "house":
            hid = s.get("id", "")
            put(rect_cells([s["pos"][0], s["pos"][1], 32, 32]), "H")
    for hs in fr["hotspots"]:
        put({(hs["pos"][0] // S, hs["pos"][1] // S)}, "O")
    sp = d["start_pos"]
    put({(sp[0] // S, sp[1] // S)}, "S")
    return m

if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "a1_1926"
    fr = [f for f in d["frames"] if f["id"] == which][0]
    m = frame_map(fr)
    print("frame", which)
    print("    " + "".join(str(i // 10 % 10) if i % 10 == 0 else " " for i in range(GW)))
    for gy in range(GH):
        row = "".join(m.get((gx, gy), ".") for gx in range(GW))
        print("%3d %s" % (gy, row))