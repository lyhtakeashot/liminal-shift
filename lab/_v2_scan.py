"""v2 落点扫描（只读）：先剥掉 v1 装饰，再在干净地形上找零冲突空窗。

用法：python lab/_v2_scan.py [宽 高]   缺省 24x16
"""
import json
import sys

sys.path.insert(0, "lab")
import _dress_verify as V
import _dress_v1 as D1

TILE, GW, GH = V.TILE, V.GW, V.GH


def is_v1_dress_shape(s):
    if "note" in s:
        return True
    if s.get("label") in ("山", "围栏", "崖", "坡肩"):
        return True
    if s.get("type") == "house" and str(s.get("id", "")).startswith("empty_"):
        return True
    return False


def strip_v1(doc):
    for f in doc["frames"]:
        f["shapes"] = [s for s in f["shapes"] if not is_v1_dress_shape(s)]
        f["hotspots"] = [h for h in f.get("hotspots", [])
                         if "门锁着" not in str(h.get("title", ""))]
    return doc


doc = strip_v1(V.load_frames())
frames = doc["frames"]
houses = {k: v for k, v in V.load_houses().items() if not k.startswith("empty_")}
free, road, water, lot, field, solid = D1.build_masks(frames, houses)
prot = D1.protected_cells(frames, houses)
bad = road | water | lot | field | solid | prot

print("stripped shapes:", [len(f["shapes"]) for f in frames])
print("bad cells:", len(bad), " (road %d water %d lot %d field %d solid %d prot %d)"
      % (len(road), len(water), len(lot), len(field), len(solid), len(prot)))

w = int(sys.argv[1]) if len(sys.argv) > 1 else 24
h = int(sys.argv[2]) if len(sys.argv) > 2 else 16

cells_bad = [[(gx, gy) in bad for gx in range(GW)] for gy in range(GH)]
rows = []
for gy in range(GH - h + 1):
    acc = [0] * (GW - w + 1)
    for dy in range(h):
        line = cells_bad[gy + dy]
        run = 0
        for gx in range(w):
            run += 1 if line[gx] else 0
        if run:
            acc[0] += run
        for gx in range(1, GW - w + 1):
            run -= 1 if line[gx - 1] else 0
            run += 1 if line[gx + w - 1] else 0
            if run:
                acc[gx] += run
    for gx, v in enumerate(acc):
        if v == 0:
            rows.append((gy, gx))

# 合并同一行里连续起点
grouped = {}
for gy, gx in rows:
    grouped.setdefault(gy, []).append(gx)
print("\n== %d×%d 格零冲突窗口（左上角格坐标，合并为区间）==" % (w, h))
for gy in sorted(grouped):
    xs = grouped[gy]
    segs = []
    s = p = xs[0]
    for x in xs[1:]:
        if x == p + 1:
            p = x
            continue
        segs.append((s, p))
        s = p = x
    segs.append((s, p))
    segs = [seg for seg in segs if seg[1] - seg[0] >= 0]
    print("gy%3d  " % gy + "  ".join("gx%d..%d" % (a, b) for a, b in segs))
