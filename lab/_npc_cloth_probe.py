# -*- coding: utf-8 -*-
"""看原画第 9 帧与输出图的像素分类图（设计 reshape 用，纯只读）。

用法：
  python lab/_npc_cloth_probe.py src      # 32x32 原画：按色组打符号
  python lab/_npc_cloth_probe.py out <name>   # 32x64 输出：按亮度+色相打符号
"""
import sys

from PIL import Image

SHEET = "美术资产/主角/Sprite-主角-Sheet.png"
FRAME = 9
S = 32

HAIR = {(47, 38, 26), (72, 53, 27), (88, 69, 47), (106, 76, 54),
        (132, 112, 86), (167, 145, 120), (193, 177, 143)}
CLOTH = {(61, 61, 60), (74, 74, 74), (100, 100, 99), (125, 125, 124),
         (149, 149, 148), (197, 197, 194)}
SHIRT = {(213, 200, 170), (236, 236, 227), (242, 227, 201)}
SKIN = {(238, 193, 156), (225, 162, 143), (158, 112, 99), (170, 102, 93)}
GOLD = {(176, 134, 24), (205, 160, 76), (236, 220, 128)}
EYE = {(94, 26, 52), (198, 125, 156)}


def src():
    im = Image.open(SHEET).convert("RGBA")
    im = im.crop((FRAME * S, 0, (FRAME + 1) * S, S))
    p = im.load()
    print("    " + "".join(str(x % 10) for x in range(S)))
    for y in range(S):
        row = []
        for x in range(S):
            r, g, b, a = p[x, y]
            t = (r, g, b)
            if a == 0:
                row.append(".")
            elif t in HAIR:
                row.append("H")
            elif t in CLOTH:
                row.append("C")
            elif t in SHIRT:
                row.append("W")
            elif t in SKIN:
                row.append("s")
            elif t in GOLD:
                row.append("G")
            elif t in EYE:
                row.append("e")
            else:
                row.append("?")
        print("%2d  %s" % (y, "".join(row)))


def out(name):
    im = Image.open("assets/npc/%s.png" % name).convert("RGBA")
    W, H = im.size
    p = im.load()
    print("    " + "".join(str(x % 10) for x in range(W)))
    for y in range(H):
        row = []
        for x in range(W):
            r, g, b, a = p[x, y]
            if a == 0:
                row.append(".")
                continue
            mx = max(r, g, b)
            mn = min(r, g, b)
            sat = 0 if mx == 0 else (mx - mn) / float(mx)
            if mx < 30:
                row.append("#")           # 近黑
            elif mx < 60:
                row.append("+" if sat > 0.25 else "-")
            elif mx < 100:
                row.append("o" if sat > 0.25 else "=")
            elif mx < 160:
                row.append("O" if sat > 0.25 else "n")
            else:
                row.append("@" if sat > 0.25 else "M")
        print("%2d  %s" % (y, "".join(row)))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "out":
        out(sys.argv[2])
    else:
        src()