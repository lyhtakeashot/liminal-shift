import json, sys
sys.stdout.reconfigure(encoding="utf-8")
from _a13_map import frame_map, d

fr = {f["id"]: f for f in d["frames"]}
for fid in ("a1_1926", "a4_2001", "a5_2026"):
    m = frame_map(fr[fid])
    print("==", fid)
    for gy in range(48, 96):
        row = "".join(m.get((gx, gy), ".") for gx in range(150))
        w = 0
        while w < 150 and row[w] == "M":
            w += 1
        e = 0
        while e < 150 and row[149 - e] == "M":
            e += 1
        print("%3d westM=%2d eastM=%2d free=[%d,%d] %s" % (
            gy, w, e, w, 149 - e, row[w:min(150 - e, w + 46)]))