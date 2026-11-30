#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""_furn2_diff.py — 对比两张同尺寸 png 的像素差异（调细节通道用）。

用法: python lab/_furn2_diff.py <before.png> <after.png>
输出: 每种 (from -> to) 的像素数、包围盒、逐行计数摘要。
"""
import os
import sys
from collections import defaultdict

from PIL import Image


def key(c):
    return "#%02X%02X%02X" % c[:3] if c[3] else "----"


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    a = Image.open(sys.argv[1]).convert("RGBA")
    b = Image.open(sys.argv[2]).convert("RGBA")
    if a.size != b.size:
        print("SIZE_DIFF %s %s" % (a.size, b.size))
        return
    pa, pb = a.load(), b.load()
    w, h = a.size
    groups = defaultdict(list)
    for y in range(h):
        for x in range(w):
            if pa[x, y] != pb[x, y]:
                groups[(key(pa[x, y]), key(pb[x, y]))].append((x, y))
    print("DIFF %dx%d changed=%d kinds=%d"
          % (w, h, sum(len(v) for v in groups.values()), len(groups)))
    for (f, t), pts in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        rows = defaultdict(int)
        for (x, y) in pts:
            rows[y] += 1
        top = sorted(rows.items(), key=lambda kv: -kv[1])[:6]
        print("  %s -> %s  n=%-4d bbox=x%d..%d y%d..%d  rows=%s"
              % (f, t, len(pts), min(xs), max(xs), min(ys), max(ys),
                 " ".join("y%d:%d" % r for r in top)))


if __name__ == "__main__":
    main()