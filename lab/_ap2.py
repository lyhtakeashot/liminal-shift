import sys
sys.stdout.reconfigure(encoding="utf-8")
p=r"lab\_npc_grid.py"
t=open(p,encoding="utf-8-sig").read()

# 1) 把金色配件也纳入映射，避免整张图残留主角的黄拉链
for k in ("head","body","legs"):
    pass
t=t.replace('"A": (0x3A, 0x47, 0x5A), "C": (0x8A, 0x7A, 0x62)},',
            '"A": (0x3A, 0x47, 0x5A), "C": (0x8A, 0x7A, 0x62),\n                 "w": (0x52, 0x62, 0x7A), "x": (0x5E, 0x70, 0x8A), "y": (0x6A, 0x7C, 0x96)},')

# 2) 加轮廓改造：帽子 / 头巾 / 胡子
t=t.replace('''def build(rid, grid=None):''','''HAIR = set("abcdnqef")


def reshape(rid, grid):
    """在主角轮廓上做年代感改造：草帽、头巾、胡子、驼背。"""
    g = [list(r) for r in grid]
    if rid in ("w1", "w3"):
        # 头巾：盖住整颗头发，后脑留一个结
        scarf = "d" if rid == "w1" else "e"
        for y in range(0, 9):
            for x in range(32):
                if g[y][x] in HAIR:
                    g[y][x] = scarf
        g[8][8] = "c"
        g[9][7] = "c"
        g[9][8] = "c"
    if rid == "m1":
        # 草帽：帽顶 + 宽帽檐
        for y in range(0, 5):
            for x in range(32):
                if g[y][x] in HAIR:
                    g[y][x] = "d" if y < 3 else "e"
        for x in range(4, 24):
            g[4][x] = "f" if x % 3 else "d"
        for x in range(5, 23):
            g[5][x] = "e" if g[5][x] != "." else "."
    if rid in ("m1", "m3"):
        # 胡子：脸下半圈
        for y in range(9, 12):
            for x in range(12, 22):
                if g[y][x] in HAIR or g[y][x] in "fgh":
                    g[y][x] = "c"
    return ["".join(r) for r in g]


def build(rid, grid=None):''')
t=t.replace('    grid = grid or hero_grid()\n    pal = PAL[rid]',
            '    grid = reshape(rid, grid or hero_grid())\n    pal = PAL[rid]')
open(p,"w",encoding="utf-8",newline="\n").write(t)
print("patched reshape")
