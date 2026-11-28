# -*- coding: utf-8 -*-
"""崖面：学星露谷的"块面岩"，出 3 种候选风格 + 与游戏地面的对照条。

先量了本作地面的真实参数（`lab/_palette.py`）：
  ground_a4  mean=(109,104,79) lum 97..112  sat 0.28
  ground_a1  mean=(109,121,76) lum 106..120 sat 0.38
  field      mean=(107,101,69) lum 84..113  sat 0.40
  ← 对比带只有 14~29 个灰阶，饱和度 0.28~0.40

而被用户否掉的崖面是 (100,94,81) lum 91..97 **范围只有 6、饱和 0.18** ⇒ 又灰又平，
所以看着像"灰布上撒了几颗杂质"。

本脚本按同一套参数做：亮度比草地低 ~10（崖面背光），饱和 0.30，块内对比 20~25。
"""
import math
import random
from PIL import Image

N = 512
# 暖灰三阶（h≈36°，s≈0.30，亮度 87/101/113）
T = [(122, 110, 86), (112, 100, 78), (97, 86, 66)]
PALE = (132, 120, 95)   # 受光亮边
DEEP = (84, 74, 57)     # 凹处


def _wrap(d, n=N):
    return n - d if d > n * 0.5 else d


# ---------------- 风格 A：块面岩（Voronoi 大块，每块上亮下暗） ----------------
def style_blocks(seed, count=18, elong=0.62):
    rnd = random.Random(seed)
    sx = [rnd.random() * N for _ in range(count)]
    sy = [rnd.random() * N for _ in range(count)]
    own = [[0] * N for _ in range(N)]
    for y in range(N):
        for x in range(N):
            best, bd = 0, 1e18
            for i in range(count):
                dx = _wrap(abs(x - sx[i]))
                dy = _wrap(abs(y - sy[i])) * elong
                d = dx * dx + dy * dy
                if d < bd:
                    bd, best = d, i
            own[y][x] = best
    tone = [rnd.choice((0, 1, 1, 2)) for _ in range(count)]
    img = Image.new("RGB", (N, N))
    px = img.load()
    for y in range(N):
        for x in range(N):
            px[x, y] = T[tone[own[y][x]]]
    # 每块的上沿受光、下沿背光 —— 这才是"块面立体"，不是描边
    for y in range(N):
        for x in range(N):
            o = own[y][x]
            up = own[(y - 1) % N][x]
            dn = own[(y + 1) % N][x]
            if up != o:
                px[x, y] = PALE
            elif dn != o:
                px[x, y] = DEEP
    return img


# ---------------- 风格 B：层理岩（横向岩层 + 竖向裂缝） ----------------
def style_strata(seed):
    rnd = random.Random(seed)
    img = Image.new("RGB", (N, N))
    px = img.load()
    y = 0
    bands = []
    while y < N:
        h = rnd.randint(9, 26)
        bands.append((y, min(N, y + h), rnd.choice((0, 1, 1, 2))))
        y += h
    for (y0, y1, t) in bands:
        for yy in range(y0, y1):
            for x in range(N):
                px[x, yy] = T[t]
        for x in range(N):            # 层界：上亮下暗
            px[x, y0] = PALE if (y0 - 1) >= 0 or True else T[t]
            if y1 - 1 < N:
                px[x, y1 - 1] = DEEP
    # 竖向裂隙：穿过 1~3 层，左右抖动
    for _ in range(70):
        x = rnd.randrange(N)
        y = rnd.randrange(N)
        ln = rnd.randint(12, 46)
        for i in range(ln):
            xx = (x + rnd.choice((-1, 0, 0))) % N
            yy = (y + i) % N
            px[xx, yy] = DEEP
    return img


# ---------------- 风格 C：块面 + 碎石（大块为主，底部散小石） ----------------
def style_mixed(seed):
    base = style_blocks(seed, count=14, elong=0.55)
    rnd = random.Random(seed + 991)
    img = base.copy()
    px = img.load()
    for _ in range(120):
        cx = rnd.randrange(N)
        cy = rnd.randrange(N)
        rad = rnd.randint(3, 7)
        for dy in range(-rad, rad + 1):
            for dx in range(-rad, rad + 1):
                if dx * dx + dy * dy * 1.6 > rad * rad:
                    continue
                x = (cx + dx) % N
                y = (cy + dy) % N
                px[x, y] = T[2] if dy > 0 else T[0]
        for dx in range(-rad, rad + 1):
            x = (cx + dx) % N
            y = (cy + rad) % N
            px[x, y] = DEEP
    return img


variants = {"A": style_blocks, "B": style_strata, "C": style_mixed}
for name, fn in variants.items():
    im = fn(20261128)
    im.save("lab/_shots/cliff_cand_%s.png" % name)
    im.save("assets/village/scene/cliff_rock_v%s.png" % name)

# 对照条：草坪 | A | B | C，各 256 宽，看清楚"是不是一个画师"
strip = Image.new("RGB", (256 * 4, 256))
g = Image.open("assets/village/scene/ground_a1_tiles.png").convert("RGB")
gt = Image.new("RGB", (256, 256))
for yy in range(0, 256, 32):
    for xx in range(0, 256, 32):
        gt.paste(g, (xx, yy))
strip.paste(gt, (0, 0))
for i, name in enumerate(("A", "B", "C")):
    crop = Image.open("lab/_shots/cliff_cand_%s.png" % name).crop((64, 64, 320, 320)).resize((256, 256))
    strip.paste(crop, (256 * (i + 1), 0))
strip.save("lab/_shots/cliff_styles.png")
print("OK A/B/C")