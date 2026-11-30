#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""_furn2_k1.py — 实验：K=1（原生 32px 密度）vs K=2（现状半尺寸放大）对比稿。

只写 lab/_shots/ 下的预览，不覆盖 assets。用途：判断「精度不像 32px」的正解是
补细节还是直接把绘制分辨率翻倍。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import _mk_furn as M

OUT = os.path.join(M.LAB, "_shots", "f2_k1")
ITEMS = [("课桌", 2, 1), ("讲台", 4, 1), ("长凳", 3, 1), ("书架", 1, 2),
         ("黑板", 4, 1), ("荣誉榜", 1, 3), ("柜", 1, 1), ("床", 2, 2)]


def main():
    if not os.path.isdir(OUT):
        os.makedirs(OUT)
    for (nm, w, h) in ITEMS:
        slug = M.SPECS[nm][0]
        for k in (1, 2):
            M.K = k
            p = M.draw_one(nm, w, h)
            p.im.save(os.path.join(OUT, "%s_%dx%d_k%d.png" % (slug, w, h, k)))
        M.K = 2
        print("K1K2 %s %dx%d" % (slug, w, h))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()