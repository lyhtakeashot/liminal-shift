"""自由窗带图：给定 (宽,高) 格，逐行打印「以该格为左上角」是否放得下。
'.' = 0 违禁 0 压田   'f' = 0 违禁但压田   '#' = 违禁
只读。用法: python lab/_dress_runs.py 10 5
"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _dress_verify import GW, GH, load_frames, load_houses
import _dress_v1 as V1


def main():
    w = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    h = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    doc = load_frames()
    houses = load_houses()
    free, road, water, lot, field, solid = V1.build_masks(doc["frames"], houses)
    prot = V1.protected_cells(doc["frames"], houses)
    bad = road | water | lot | solid | prot
    rows = list(range(34, 64)) + list(range(96, GH - h + 1))
    print("=== %d×%d 格：左上角可放性（列 = gx 0..%d）===" % (w, h, GW - w))
    print("      " + "".join(str((gx // 10) % 10) for gx in range(0, GW - w + 1)))
    print("      " + "".join(str(gx % 10) for gx in range(0, GW - w + 1)))
    for gy in rows:
        line = []
        for gx in range(0, GW - w + 1):
            cells = [(gx + dx, gy + dy) for dy in range(h) for dx in range(w)]
            if any(c in bad for c in cells):
                line.append("#")
            elif any(c in field for c in cells):
                line.append("f")
            else:
                line.append(".")
        print("gy%3d %s" % (gy, "".join(line)))


if __name__ == "__main__":
    main()