"""找空位：给 (宽,高) 格数，扫全图列出「0 违禁」的落点，按压田格数排序。

只读。用法: python lab/_dress_find.py [w] [h] [--n 20]
"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _dress_verify import TILE, GW, GH, load_frames, load_houses
import _dress_v1 as V1


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    n_top = 20
    if "--n" in sys.argv:
        n_top = int(sys.argv[sys.argv.index("--n") + 1])
    sizes = []
    if len(args) >= 2:
        sizes = [(int(args[0]), int(args[1]))]
    else:
        sizes = [(10, 5), (11, 7), (14, 8), (12, 1), (12, 5)]

    doc = load_frames()
    frames = doc["frames"]
    houses = load_houses()
    free, road, water, lot, field, solid = V1.build_masks(frames, houses)
    prot = V1.protected_cells(frames, houses)
    bad = road | water | lot | solid | prot

    # 路面带（两代主路 gy46..53）参考中心
    for w, h in sizes:
        print("== %d×%d 格 ==" % (w, h))
        cands = []
        for gy in range(-1, GH - h + 2):
            for gx in range(-1, GW - w + 2):
                cells = [(gx + dx, gy + dy) for dy in range(h) for dx in range(w)]
                if any(c in bad for c in cells):
                    continue
                f = sum(1 for c in cells if c in field)
                outb = sum(1 for c in cells if not (0 <= c[0] < GW and 0 <= c[1] < GH))
                # 距离最近路面带（gy46..53）
                above = max(0, 46 - gy)
                below = max(0, (gy + h - 1) - 53)
                dist = min(above if above else 999, below if below else 999)
                if dist <= 0:
                    continue
                cands.append((dist, f, outb, gx, gy))
        cands.sort()
        for dist, f, outb, gx, gy in cands[:n_top]:
            print("  gx%3d gy%3d px(%5d,%5d) 压田%3d 越界%d 离路带%d格"
                  % (gx, gy, gx * TILE, gy * TILE, f, outb, dist))
        print("  共 %d 个候选" % len(cands))


if __name__ == "__main__":
    main()