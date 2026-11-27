"""按「主角那一帧」逐格改色 + 改轮廓，做出风格与主角完全同源的 NPC 贴图。

做法：转录主角 frame 9（侧身朝右）的 32×32 像素网格，再按区域换色：
  y <= 12  头部（发/帽/头巾/脸）
  13..20   上身（衣）
  21..31   下身（裤/鞋）
每个区域给一张 char→color 映射；不在映射里的 char 原样保留（脸、眼、描边）。
另外支持 patch：按 (x, y) 直接覆盖某一格，用来加帽子、胡子、驼背这类轮廓改动。

    python lab/_npc_grid.py w1
    python lab/_npc_grid.py --dump w1     # 只看字符网格
"""

import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

from PIL import Image

SHEET = r"美术资产/主角/Sprite-主角-Sheet.png"
HERO_FRAME = 9
BG = (104, 116, 74)

# 主角原始调色板（转录用）
CHARS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"


def load_hero():
    src = Image.open(SHEET).convert("RGBA")
    return src.crop((HERO_FRAME * 32, 0, HERO_FRAME * 32 + 32, 32))


def hero_grid():
    f = load_hero()
    colors = {}
    grid = []
    for y in range(32):
        row = []
        for x in range(32):
            p = f.getpixel((x, y))
            if p[3] < 128:
                row.append(".")
                continue
            c = p[:3]
            if c not in colors:
                colors[c] = CHARS[len(colors)]
            row.append(colors[c])
        grid.append("".join(row))
    return grid


# ---------------------------------------------------------------- 六人配色
# 键是主角的 char，值是目标色；None 表示保持原样（脸/眼/描边）。
PAL = {
    "w1": {
        "head": {"a": (0x7A, 0x7A, 0x7A), "b": (0x8E, 0x8E, 0x8E), "c": (0x66, 0x66, 0x66),
                 "d": (0xA8, 0xA8, 0xA8), "e": (0xB8, 0xB8, 0xB8), "f": (0xC8, 0xC8, 0xC8),
                 "n": (0x5A, 0x5A, 0x5A), "q": (0x4A, 0x4A, 0x4A)},
        "body": {"t": (0x2E, 0x3A, 0x4A), "s": (0x3E, 0x4C, 0x5E), "k": (0x52, 0x62, 0x7A),
                 "z": (0x44, 0x53, 0x68), "j": (0x5A, 0x6C, 0x86), "l": (0x4E, 0x5E, 0x74),
                 "A": (0x3A, 0x47, 0x5A), "C": (0x8A, 0x7A, 0x62),
                 "w": (0x52, 0x62, 0x7A), "x": (0x5E, 0x70, 0x8A), "y": (0x6A, 0x7C, 0x96)},
        "legs": {"t": (0x2A, 0x26, 0x20), "s": (0x4A, 0x46, 0x40), "k": (0x6E, 0x70, 0x6E),
                 "z": (0x7E, 0x80, 0x7C), "A": (0x8E, 0x90, 0x8C), "l": (0x9A, 0x9A, 0x96),
                 "v": (0x2A, 0x26, 0x20), "r": (0x3A, 0x36, 0x30)},
        "patch": {},
    },
    "w2": {
        "head": {"a": (0x24, 0x1E, 0x1C), "b": (0x36, 0x2C, 0x28), "c": (0x1A, 0x16, 0x14),
                 "d": (0x46, 0x38, 0x32), "e": (0x54, 0x44, 0x3C), "f": (0x62, 0x50, 0x46),
                 "n": (0x1A, 0x16, 0x14), "q": (0x14, 0x10, 0x0E)},
        "body": {"t": (0x3A, 0x2C, 0x50), "s": (0x4A, 0x3A, 0x64), "k": (0x5C, 0x4A, 0x7A),
                 "z": (0x4E, 0x3E, 0x6A), "j": (0x6A, 0x58, 0x88), "l": (0x58, 0x46, 0x76),
                 "A": (0x44, 0x36, 0x5E), "C": (0x7A, 0x3A, 0x3A)},
        "legs": {"t": (0x2A, 0x30, 0x44), "s": (0x3A, 0x42, 0x5A), "k": (0x4A, 0x54, 0x70),
                 "z": (0x52, 0x5C, 0x78), "A": (0x5E, 0x68, 0x84), "l": (0x6A, 0x74, 0x90),
                 "v": (0x2A, 0x26, 0x20), "r": (0x38, 0x34, 0x2C)},
        "patch": {},
    },
    "m1": {
        # a/b/c = 短黑发（帽子底下露出来的那圈），d/e/f = 草帽色
        "head": {"a": (0x33, 0x28, 0x1C), "b": (0x45, 0x36, 0x26), "c": (0x28, 0x1E, 0x14),
                 "d": (0xC0, 0xA6, 0x60), "e": (0xD0, 0xB6, 0x70), "f": (0xE0, 0xC8, 0x88),
                 "n": (0x28, 0x1E, 0x14), "q": (0x20, 0x18, 0x10)},
        "body": {"t": (0x6E, 0x5A, 0x30), "s": (0x8A, 0x74, 0x40), "k": (0xA0, 0x88, 0x4C),
                 "z": (0x8E, 0x78, 0x44), "j": (0xB0, 0x98, 0x5A), "l": (0x94, 0x7C, 0x46),
                 "A": (0x7E, 0x68, 0x38), "C": (0x5A, 0x46, 0x2A)},
        "legs": {"t": (0x2E, 0x2A, 0x24), "s": (0x3E, 0x38, 0x30), "k": (0x40, 0x38, 0x30),
                 "z": (0x48, 0x40, 0x36), "A": (0x52, 0x4A, 0x3E), "l": (0x5C, 0x54, 0x46),
                 "v": (0x24, 0x20, 0x1A), "r": (0x30, 0x2C, 0x24)},
        "patch": {},
    },
    "m2": {
        "head": {"a": (0x3A, 0x28, 0x1C), "b": (0x50, 0x38, 0x26), "c": (0x2E, 0x1E, 0x14),
                 "d": (0x62, 0x46, 0x30), "e": (0x70, 0x52, 0x38), "f": (0x7E, 0x5E, 0x40),
                 "n": (0x2A, 0x1A, 0x12), "q": (0x22, 0x14, 0x0E)},
        "body": {"t": (0x24, 0x2E, 0x40), "s": (0x30, 0x3C, 0x52), "k": (0x3E, 0x4C, 0x66),
                 "z": (0x36, 0x42, 0x5A), "j": (0x48, 0x58, 0x74), "l": (0x3C, 0x48, 0x60),
                 "A": (0x2E, 0x38, 0x4A), "C": (0x8A, 0x6A, 0x3A)},
        "legs": {"t": (0x28, 0x28, 0x2A), "s": (0x36, 0x36, 0x38), "k": (0x44, 0x44, 0x46),
                 "z": (0x4C, 0x4C, 0x4E), "A": (0x56, 0x56, 0x58), "l": (0x60, 0x60, 0x62),
                 "v": (0x22, 0x22, 0x24), "r": (0x2E, 0x2E, 0x30)},
        "patch": {},
    },
    "w3": {
        "head": {"a": (0xD8, 0xD8, 0xD4), "b": (0xEA, 0xEA, 0xE6), "c": (0xC0, 0xC0, 0xBC),
                 "d": (0xF0, 0xF0, 0xEC), "e": (0xF6, 0xF6, 0xF2), "f": (0xFA, 0xFA, 0xF6),
                 "n": (0xB0, 0xB0, 0xAC), "q": (0x9A, 0x9A, 0x96)},
        "body": {"t": (0x3E, 0x3E, 0x42), "s": (0x4E, 0x4E, 0x52), "k": (0x5E, 0x5E, 0x62),
                 "z": (0x54, 0x54, 0x58), "j": (0x6E, 0x6E, 0x72), "l": (0x5A, 0x5A, 0x5E),
                 "A": (0x48, 0x48, 0x4C), "C": (0x7E, 0x2E, 0x30)},
        "legs": {"t": (0x26, 0x24, 0x22), "s": (0x34, 0x32, 0x30), "k": (0x3C, 0x3A, 0x38),
                 "z": (0x44, 0x42, 0x40), "A": (0x4C, 0x4A, 0x48), "l": (0x54, 0x52, 0x50),
                 "v": (0x1E, 0x1C, 0x1A), "r": (0x28, 0x26, 0x24)},
        "patch": {},
    },
    "m3": {
        "head": {"a": (0x8E, 0x8E, 0x88), "b": (0xA6, 0xA6, 0xA0), "c": (0x76, 0x76, 0x70),
                 "d": (0xBA, 0xBA, 0xB4), "e": (0xC8, 0xC8, 0xC2), "f": (0xD6, 0xD6, 0xD0),
                 "n": (0x66, 0x66, 0x60), "q": (0x56, 0x56, 0x50)},
        "body": {"t": (0x2A, 0x3A, 0x2E), "s": (0x38, 0x4A, 0x3C), "k": (0x46, 0x5A, 0x4A),
                 "z": (0x3E, 0x50, 0x42), "j": (0x52, 0x68, 0x58), "l": (0x44, 0x56, 0x48),
                 "A": (0x32, 0x42, 0x36), "C": (0xB0, 0xB0, 0xA8)},
        "legs": {"t": (0x28, 0x2E, 0x3E), "s": (0x34, 0x3A, 0x4C), "k": (0x3E, 0x44, 0x56),
                 "z": (0x46, 0x4C, 0x5E), "A": (0x4E, 0x54, 0x66), "l": (0x56, 0x5C, 0x6E),
                 "v": (0x20, 0x24, 0x30), "r": (0x2A, 0x2E, 0x3A)},
        "patch": {},
    },
}


HAIR = set("abcdnqef")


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
        for y in range(0, 6):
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


def build(rid, grid=None):
    grid = reshape(rid, grid or hero_grid())
    pal = PAL[rid]
    f = load_hero()
    # char → 原色
    src_colors = {}
    for y in range(32):
        for x in range(32):
            p = f.getpixel((x, y))
            if p[3] < 128:
                continue
            c = p[:3]
            if c not in src_colors.values():
                src_colors[grid[y][x]] = c
    out = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    for y in range(32):
        for x in range(32):
            ch = grid[y][x]
            if ch == ".":
                continue
            if y <= 12:
                col = pal["head"].get(ch)
            elif y <= 20:
                col = pal["body"].get(ch)
            else:
                col = pal["legs"].get(ch)
            if ch in "wxy" and col is None:
                col = pal["body"].get("k")   # 主角身上的金饰按衣料处理，别留黄拉链
            if col is None:
                col = src_colors[ch]
            if (x, y) in pal["patch"]:
                col = pal["patch"][(x, y)]
            out.putpixel((x, y), col + (255,))
    return out


def sheet(imgs, path, scale=8):
    w = len(imgs) * (32 * scale + 10) + 10
    pv = Image.new("RGB", (w, 32 * scale + 20), BG)
    for i, im in enumerate(imgs):
        t = Image.new("RGBA", (32 * scale, 32 * scale), BG + (255,))
        t.alpha_composite(im.resize((32 * scale, 32 * scale), Image.NEAREST))
        pv.paste(t.convert("RGB"), (10 + i * (32 * scale + 10), 10))
    pv.save(path)
    print("->", path)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--dump" in sys.argv:
        print("\n".join(hero_grid()))
    ids = args or ["w1"]
    imgs = [load_hero()] + [build(r) for r in ids]
    sheet(imgs, r"lab/_shots/_grid_%s.png" % "_".join(ids))
    if "--write" in sys.argv:
        os.makedirs("assets/npc", exist_ok=True)
        for r in ids:
            build(r).save(r"assets/npc/%s.png" % r)
            print("write assets/npc/%s.png" % r)