# -*- coding: utf-8 -*-
"""map v6 S1-S6 self check. Output UTF-8 to lab/_v6_selfcheck_out.txt."""
import json, io

TILE = 32.0
cur = json.load(io.open("data/frames.json", encoding="utf-8"))
bef = json.load(io.open("lab/_v6_before.json", encoding="utf-8"))
FC = {f["id"]: f for f in cur["frames"]}
FP = {f["id"]: f for f in bef["frames"]}
ids = [f["id"] for f in cur["frames"]]
out = []
def P(s=""):
    out.append(str(s))

P("=== S1: shapes count five frames ===")
for k in ids:
    P("  %-9s shapes=%d" % (k, len(FC[k]["shapes"])))
P("  expected: a1 237 / a2 239 / a3 222 / a4 19 / a5 19")

P("=== S2: zheng_a4.pos and other houses ===")
a4c = FC["a4_2001"]; a4p = FP["a4_2001"]
def houses(frame):
    return {s["id"]: s["pos"] for s in frame["shapes"] if s.get("type") == "house"}
hc, hp = houses(a4c), houses(a4p)
for hid in sorted(hp):
    same = hp[hid] == hc[hid]
    P("  %-10s before=%r after=%r same=%s" % (hid, hp[hid], hc[hid], same))
P("  zheng_a4 in 格 = %r, 格 = %r" % ([v/TILE for v in hc["zheng_a4"]], hc["zheng_a4"]))

P("=== S3: a4 hotspots identical ===")
hca = a4c["hotspots"]; hpa = a4p["hotspots"]
P("  n=%d/%d equal=%s" % (len(hpa), len(hca), hpa == hca))

P("=== S4: other four frames + world + start_pos deep_equal ===")
for k in ids:
    if k == "a4_2001":
        continue
    P("  %-9s deep_equal=%s" % (k, FC[k] == FP[k]))
P("  world deep_equal=%s" % (cur.get("world") == bef.get("world")))
P("  start_pos deep_equal=%s" % (cur.get("start_pos") == bef.get("start_pos")))
P("  start_frame=%r -> %r" % (bef.get("start_frame"), cur.get("start_frame")))

P("=== S5: label==山 in five frames ===")
for k in ids:
    P("  %-9s 山 count=%d" % (k, sum(1 for s in FC[k]["shapes"] if s.get("label") == "山")))

# S6: overlap of NEW lot with all a4 shapes except zheng_a4
def bbox(s):
    t = s.get("type")
    if t == "rect":
        x, y, w, h = s["rect"]
        return (x/TILE, y/TILE, (x+w)/TILE, (y+h)/TILE)
    if t == "circle":
        cx, cy = s["center"]; r = s.get("radius", 0)
        return ((cx-r)/TILE, (cy-r)/TILE, (cx+r)/TILE, (cy+r)/TILE)
    if t == "polygon":
        pts = s.get("points", [])
        xs = [p[0]/TILE for p in pts]; ys = [p[1]/TILE for p in pts]
        return (min(xs), min(ys), max(xs), max(ys))
    return None

def overlap(a, b):
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])

new = (108.0, 58.0, 108+19, 58+12)
P("=== S6: NEW lot 格 x108..127 / y58..70 vs all a4 shapes ===")
hits = []
for s in a4c["shapes"]:
    sid = s.get("id") or s.get("title") or s.get("label") or s.get("type")
    if sid == "zheng_a4":
        continue
    bb = bbox(s)
    if bb and overlap(new, bb):
        hits.append((sid, s.get("type"), tuple(round(v,1) for v in bb)))
        P("  !! %s %s %s" % hits[-1])
P("  相交数 = %d" % len(hits))

io.open("lab/_v6_selfcheck_out.txt", "w", encoding="utf-8").write("\n".join(out) + "\n")
print("OK")
