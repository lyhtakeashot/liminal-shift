#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""_furn2_crop.py — 从实机截图里裁一块并按倍数放大（最近邻，不插值）

用法:
  python lab/_furn2_crop.py in.png out.png X Y W H [--z 6]

用途：交付的 6× 放大件必须来自**实机截图**（证明游戏里看到的就是这个），
所以先整屏截图、再裁家具所在的一块、再 ×6 最近邻放大。
"""
import sys

from PIL import Image


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    args = sys.argv[1:]
    src, dst = args[0], args[1]
    x, y, w, h = (int(v) for v in args[2:6])
    z = int(args[args.index("--z") + 1]) if "--z" in args else 6
    im = Image.open(src).convert("RGB")
    box = (x, y, x + w, y + h)
    crop = im.crop(box)
    big = crop.resize((crop.width * z, crop.height * z), Image.NEAREST)
    big.save(dst)
    print("CROP %s box=%s z=%d -> %s %s" % (src, box, z, dst, big.size))


if __name__ == "__main__":
    main()