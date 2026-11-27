"""逐行 run-length 转储，看改后每行到底被刷成什么。

用法: python lab/_n4_dump.py <name> <y0> <y1> [dir]
      dir 缺省 assets/npc；给 lab/_shots/_npc_base 就是改前。
"""
import os
import sys

from PIL import Image


def dump(path, y0, y1):
    im = Image.open(path).convert("RGBA")
    p = im.load()
    for y in range(y0, y1):
        row = []
        last = None
        n = 0
        for x in range(im.width):
            q = p[x, y]
            t = "." if q[3] == 0 else "%02x%02x%02x" % q[:3]
            if t == last:
                n += 1
            else:
                if last is not None:
                    row.append("%s*%d" % (last, n))
                last = t
                n = 1
        row.append("%s*%d" % (last, n))
        print("%2d %s" % (y, " ".join(row)))


if __name__ == "__main__":
    name = sys.argv[1]
    y0, y1 = int(sys.argv[2]), int(sys.argv[3])
    d = sys.argv[4] if len(sys.argv) > 4 else "assets/npc"
    dump(os.path.join(d, name + ".png"), y0, y1)