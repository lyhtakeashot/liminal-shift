# -*- coding: utf-8 -*-
"""输出图逐像素十六进制转储（带行号），reshape 定位用。只读。

用法： python lab/_npc_cloth_probe.py hex <name> <y0> <y1>
"""
import sys

from PIL import Image


def hexdump(name, y0, y1):
    im = Image.open("assets/npc/%s.png" % name).convert("RGBA")
    p = im.load()
    W, H = im.size
    print("     " + " ".join("%02d" % x for x in range(W)))
    for y in range(y0, min(y1 + 1, H)):
        cells = []
        for x in range(W):
            r, g, b, a = p[x, y]
            cells.append("......" if a == 0 else "%02x%02x%02x" % (r, g, b))
        print("%2d   %s" % (y, " ".join(cells)))


if __name__ == "__main__":
    hexdump(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))