import sys, json
sys.stdout.reconfigure(encoding="utf-8")
d = json.load(open("data/frames.json", encoding="utf-8"))
fr = d["frames"][4]
pts = [tuple(p) for p in fr["shapes"][6]["points"]]

def inside_evenodd(pt, poly):
    x, y = pt
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i+1) % n]
        if (y1 > y) != (y2 > y):
            xin = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if x < xin:
                inside = not inside
    return inside

xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
gx0, gx1 = min(xs)//32-1, max(xs)//32+2
gy0, gy1 = min(ys)//32-1, max(ys)//32+2
print("grid", gx0, gx1, gy0, gy1)
for gy in range(gy0, gy1):
    row = ""
    for gx in range(gx0, gx1):
        c = (gx*32+16, gy*32+16)
        row += "#" if inside_evenodd(c, pts) else "."
    print("%3d %s" % (gy, row))
