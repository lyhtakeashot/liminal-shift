import sys, json, math
sys.stdout.reconfigure(encoding="utf-8")
d = json.load(open("data/frames.json", encoding="utf-8"))
fr = d["frames"][4]
for idx in (6, 7):
    s = fr["shapes"][idx]
    print("shape", idx, "keys", sorted(s.keys()))
    print("  type", s.get("type"), "label", repr(s.get("label")), "color", s.get("color"), "width", s.get("width"), "road", s.get("road"))
    pts = s["points"]
    print("  n", len(pts), "first", pts[:6])
    jumps = 0
    for i in range(len(pts)):
        a, b = pts[i], pts[(i+1) % len(pts)]
        dist = math.hypot(b[0]-a[0], b[1]-a[1])
        if dist > 160:
            jumps += 1
            print("   jump at", i, a, "->", b, "d", round(dist))
    print("  jumps", jumps)
