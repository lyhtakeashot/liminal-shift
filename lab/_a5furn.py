import json, io
d = json.load(io.open(r"_ref/houses/houses_data.json", encoding="utf-8"))
hs = d["houses"] if isinstance(d, dict) and "houses" in d else d
h = [x for x in hs if x.get("id") == "shen_a5"][0]
furn = h.get("furniture", [])
doors = [(26, 16), (26, 20), (22, 26)]
def sample(lo, k0):
    for v in range(k0, 6000, 32):
        if lo * 32 <= v < (lo + 1) * 32:
            return v
    return None
for (cx, cy) in doors:
    px, py = sample(cx, 40), sample(cy, 240)
    hits = []
    for f in furn:
        fx, fy, fw, fh = f["rect"]
        # solid_rects 里家具矩形是 tile 坐标 * TILE；furniture_free 用 grow(-4)
        x0, y0 = fx * 32.0 + 4.0, fy * 32.0 + 4.0
        x1, y1 = (fx + fw) * 32.0 - 4.0, (fy + fh) * 32.0 - 4.0
        if x1 <= x0 or y1 <= y0:
            continue
        if px + 11 > x0 and px - 11 < x1 and py + 11 > y0 and py - 11 < y1:
            hits.append((f["name"], f["rect"]))
    print("door", (cx, cy), "sample", (px, py), "hits", hits)