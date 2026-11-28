# map v7 self-checks S1-S4, S6, S7. Prints UTF-8 lines (no GBK console issues).
import json, pathlib, io, sys, math

out = io.StringIO()
def P(s=""): out.write(str(s) + "\n")

P("=== map v7 self-check S1-S4,S6,S7 ===")
before = json.loads(pathlib.Path('lab/_tmp/map_v7_before.json').read_bytes())
after_raw = pathlib.Path('data/frames.json').read_bytes()
after = json.loads(after_raw)

def frame(o, fid):
    for f in o['frames']:
        if f.get('id') == fid: return f
    raise KeyError(fid)

def houses(o, fid):
    return {s.get('id'): s for s in frame(o, fid)['shapes'] if s.get('type') == 'house'}

# ---- S1 ----
P("--- S1 zheng_a4.pos == (76,58) 格; others unchanged ---")
hb, ha = houses(before, 'a4_2001'), houses(after, 'a4_2001')
zb, za = hb['zheng_a4']['pos'], ha['zheng_a4']['pos']
P("before zheng_a4.pos = %s px = (%.1f, %.1f) 格" % (zb, zb[0]/32, zb[1]/32))
P("after  zheng_a4.pos = %s px = (%.1f, %.1f) 格" % (za, za[0]/32, za[1]/32))
P("S1 zheng_ok=%s" % (za == [2432, 1856]))
for sid in ['market', 'shen_a4', 'zhou_a4']:
    P("S1 %-10s before=%s after=%s same=%s" % (sid, hb[sid]['pos'], ha[sid]['pos'], hb[sid]['pos'] == ha[sid]['pos']))

# ---- S2 ----
P("--- S2 a4_2001.hotspots unchanged (5) ---")
h0, h1 = frame(before, 'a4_2001')['hotspots'], frame(after, 'a4_2001')['hotspots']
P("S2 hotspots n=%d same=%s" % (len(h1), h0 == h1))

# ---- S3 ----
P("--- S3 other four frames + world/start_pos deep-equal ---")
for fid in ['a1_1926', 'a2_1951', 'a3_1976', 'a5_2026']:
    P("S3 frame %-8s deep_equal=%s" % (fid, frame(before, fid) == frame(after, fid)))
for key in ['world', 'safe_top', 'safe_bottom', 'start_frame', 'start_pos']:
    P("S3 %-12s deep_equal=%s" % (key, before[key] == after[key]))

# ---- S4 ----
P("--- S4 shapes counts 237/239/222/19/19 ---")
for fid in ['a1_1926', 'a2_1951', 'a3_1976', 'a4_2001', 'a5_2026']:
    nb, na = len(frame(before, fid)['shapes']), len(frame(after, fid)['shapes'])
    P("S4 %-8s %d -> %d unchanged=%s" % (fid, nb, na, nb == na))

# ---- S6 ----
# zheng_a4 lot = 19x12 格 => rect (2432,1856,608,384) px
# island center (2048,1664) radius 304 (R304/72 点). Reconstruct intersection tests
# with all a4 shapes using the same conventions as _mdtest/a4_rebuild_check.gd.
P("--- S6 new zheng_a4 lot vs all a4 shapes intersections ---")
lot = (2432, 1856, 608, 384)  # x,y,w,h (px)
lx, ly, lw, lh = lot

def rects_overlap(a, b):
    ax, ay, aw, ah = a; bx, by, bw, bh = b
    return ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah

def circle_rect_hit(cx, cy, r, rct):
    x, y, w, h = rct
    nx = max(x, min(cx, x + w)); ny = max(y, min(cy, y + h))
    return (cx - nx)**2 + (cy - ny)**2 <= r*r

def pt_in_poly(px, py, pts):
    inside = False
    j = len(pts) - 1
    for i in range(len(pts)):
        xi, yi = pts[i]; xj, yj = pts[j]
        if ((yi > py) != (yj > py)) and (px < (xj - xi) * (py - yi) / (yj - yi) + xi):
            inside = not inside
        j = i
    return inside

def poly_rect_hit(pts, rct):
    x, y, w, h = rct
    # vertex inside rect
    for px, py in pts:
        if x <= px <= x + w and y <= py <= y + h: return True
    # rect corner inside poly
    for cx, cy in [(x,y),(x+w,y),(x,y+h),(x+w,y+h)]:
        if pt_in_poly(cx, cy, pts): return True
    # edge-segment vs rect (sample each edge at 4px steps)
    for i in range(len(pts)):
        ax, ay = pts[i]; bx, by = pts[(i+1) % len(pts)]
        n = max(1, int(math.hypot(bx-ax, by-ay) / 4))
        for k in range(n+1):
            t = k/n; px = ax + (bx-ax)*t; py = ay + (by-ay)*t
            if x <= px <= x + w and y <= py <= y + h: return True
    return False

hit_count = 0
for i, s in enumerate(frame(after, 'a4_2001')['shapes']):
    st = s.get('type', '')
    label = s.get('label', '')
    sid = s.get('id', '')
    if sid == 'zheng_a4': continue
    hit = False
    if st == 'house':
        # lot_rect(): w = (lot[2]-lot[0]+1)*32, h = (lot[3]-lot[1]+1)*32
        lots = {'market': (41,27), 'shen_a4': (35,35), 'zhou_a4': (21,10)}
        lw2, lh2 = lots.get(sid, (19,12))
        p2 = s.get('pos', [0,0])
        hit = rects_overlap(lot, (p2[0], p2[1], (lw2+1)*32, (lh2+1)*32))
    elif st == 'rect':
        r = s.get('rect', [])
        if len(r) == 4: hit = rects_overlap(lot, tuple(r))
        elif len(r) == 2: hit = rects_overlap(lot, (r[0], r[1], 32, 32))  # fallback
    elif st == 'circle':
        c = s.get('center', []); rad = s.get('radius', 0)
        if len(c) == 2: hit = circle_rect_hit(c[0], c[1], float(rad), lot)
    elif st == 'polygon':
        pts = [tuple(map(float, p)) for p in s.get('points', [])]
        if pts: hit = poly_rect_hit(pts, lot)
    desc = "i=%d %s[%s]" % (i, st, sid or label)
    if hit is None:
        P("S6 %-38s LOT_NEEDS_HOUSESHAPE" % desc)
    else:
        P("S6 %-38s hit=%s" % (desc, hit))
        if hit: hit_count += 1
P("S6 polygon/rect/circle hit_count=%d" % hit_count)

# ---- geometry facts ----
cx, cy, R = 2048, 1664, 304  # 环岛圆心 (64,52) 格, 外沿半径 9.5 格 (304px)
dx, dy = za[0]-cx, za[1]-cy
P("S6 zheng_a4 pos dist to ring center = %.2f 格" % (math.hypot(dx, dy)/32))
P("S6 west wall x=%.0f px; ring center x=%.0f; gap=%.1f 格 (edge, R=%.0f)" % (za[0], cx, (za[0]-cx-R)/32, R))

# ---- S7 ----
P("--- S7 json.dumps byte equality ---")
dump = json.dumps(after, ensure_ascii=False, indent=2).encode('utf-8')
P("S7 byte_equal=%s raw_len=%d dump_len=%d" % (dump == after_raw, len(after_raw), len(dump)))
P("S7 before_len=%d only_diff_expected=zheng_a4.x" % len(pathlib.Path('lab/_tmp/map_v7_before.json').read_bytes()))

pathlib.Path('lab/_tmp/map_v7_selfcheck_out.txt').write_text(out.getvalue(), encoding='utf-8')
print("wrote lab/_tmp/map_v7_selfcheck_out.txt")
