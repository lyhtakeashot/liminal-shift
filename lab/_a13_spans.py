import json, sys
sys.stdout.reconfigure(encoding="utf-8")
from _a13_map import frame_map, d, S

def spans_of_row(m, gy, GW=150):
    out = []
    gx = 0
    while gx < GW:
        if (gx, gy) not in m:
            start = gx
            while gx < GW and (gx, gy) not in m:
                gx += 1
            out.append((start, gx - 1, gx - start))
        else:
            gx += 1
    return out

for fid in ("a1_1926", "a4_2001", "a5_2026"):
    fr = [f for f in d["frames"] if f["id"] == fid][0]
    m = frame_map(fr)
    print("=====", fid)
    for gy in range(8, 56):
        sp = [s for s in spans_of_row(m, gy) if s[2] >= 8]
        touches = [s for s in sp if s[0] <= 22 or s[1] >= 126]
        if touches:
            print(gy, touches)