# -*- coding: utf-8 -*-
"""崖面：两个参照方向各出 4 变体（512 无缝）。

方向一 「闪长岩风」（Minecraft diorite 的视觉特征：**浅灰底 + 密集黑白碎斑**）
  只复刻"视觉特征"，不取任何原始像素。为不脱离本项目色调，把中性灰往暖偏 4~6。
方向二 「星露谷侧面风」（SDV 崖壁：**暖灰棕 + 竖向岩块 + 块间暗缝 + 每块上沿受光**）

两套都按本作地面的统计口径收敛：亮度带跨度 20~30、饱和度 0.15~0.30。
"""
import math
import random
from PIL import Image

N = 512


# ---------------- 闪长岩风 ----------------
DIO = [(214, 210, 202), (198, 194, 186), (180, 176, 168), (162, 158, 150), (146, 142, 134)]


def make_diorite(seed):
    rnd = random.Random(seed)
    img = Image.new("RGB", (N, N))
    px = img.load()
    field = [[2.0] * N for _ in range(N)]          # 以中间阶为基准
    # 密集碎斑：1~2px，正负都有，模拟 diorite 的黑白斑点
    for _ in range(46000):
        cx = rnd.randrange(N)
        cy = rnd.randrange(N)
        rad = rnd.choice((0, 0, 1, 1, 1, 2))
        d = rnd.choice((-1.0, -1.0, -1.0, 1.0, 1.0))
        for dy in range(-rad, rad + 1):
            for dx in range(-rad, rad + 1):
                if dx * dx + dy * dy > rad * rad:
                    continue
                x = (cx + dx) % N
                y = (cy + dy) % N
                field[y][x] += d
    # 大尺度明暗（否则是一张均匀砂纸）
    for _ in range(18):
        cx = rnd.randrange(N)
        cy = rnd.randrange(N)
        rad = rnd.randint(70, 170)
        sgn = rnd.choice((-0.8, 0.8))
        for dy in range(-rad, rad + 1):
            y = (cy + dy) % N
            span = int((rad * rad - dy * dy) ** 0.5)
            if span <= 0:
                continue
            for dx in range(-span, span + 1):
                x = (cx + dx) % N
                field[y][x] += sgn * (1.0 - (dx * dx + dy * dy) / float(rad * rad))
    for y in range(N):
        for x in range(N):
            idx = int(round(2.0 + field[y][x] * 0.55))
            idx = max(0, min(len(DIO) - 1, idx))
            px[x, y] = DIO[idx]
    return img


# ---------------- 星露谷侧面风 ----------------
SDV = [(132, 121, 101), (118, 108, 90), (104, 95, 79), (92, 84, 70)]
SDV_HI = (150, 138, 116)
SDV_LO = (76, 69, 57)


def make_sdv(seed):
    rnd = random.Random(seed)
    img = Image.new("RGB", (N, N))
    px = img.load()
    # 竖向岩块：宽度不等，边界不齐（每列独立抖动的接缝）
    xs = []
    x = 0
    while x < N:
        w = rnd.randint(26, 64)
        xs.append(x)
        x += w
    owner = [0] * N
    for i, x0 in enumerate(xs):
        x1 = xs[i + 1] if i + 1 < len(xs) else N
        for xx in range(x0, x1):
            owner[xx] = i
    tone = [rnd.choice((0, 1, 1, 2, 3)) for _ in range(len(xs))]
    for y in range(N):
        for x in range(N):
            px[x, y] = SDV[tone[owner[x]]]
    # 块内颗粒（少量，保持平涂感）
    for _ in range(14000):
        x = rnd.randrange(N)
        y = rnd.randrange(N)
        d = rnd.choice((-1, -1, 1))
        r, g, b = px[x, y]
        k = 1.0 + d * 0.035
        px[x, y] = (min(255, int(r * k)), min(255, int(g * k)), min(255, int(b * k)))
    # 块间接缝：暗 1~2px，左右各自抖动；接缝右侧补一条受光亮线
    for i in range(len(xs)):
        if i == 0:
            continue
        bx = xs[i]
        for y in range(N):
            jx = bx + int(math.sin(y * 0.031 + i * 1.7) * 2.4) % N
            px[jx % N, y] = SDV_LO
            if rnd.random() < 0.5:
                px[(jx + 1) % N, y] = SDV_LO
            px[(jx + 2) % N, y] = SDV_HI
    # 横向断口：短、不连续，避免成层理
    for _ in range(46):
        x0 = rnd.randrange(N)
        y0 = rnd.randrange(N)
        ln = rnd.randint(14, 40)
        for i in range(ln):
            if rnd.random() < 0.25:
                continue
            x = (x0 + i) % N
            y = (y0 + int(math.sin(i * 0.4) * 1.5)) % N
            px[x, y] = SDV_LO
    return img


for i in range(1, 5):
    make_diorite(20261128 + i * 313).save("assets/village/scene/cliff_rock_dio%d.png" % i)
    make_sdv(20261128 + i * 419).save("assets/village/scene/cliff_rock_sdv%d.png" % i)

# 对照条：草坪 | 闪长岩 | 星露谷风 | 闪长岩放大2×
g = Image.open("assets/village/scene/ground_a1_tiles.png").convert("RGB")
gt = Image.new("RGB", (256, 256))
for yy in range(0, 256, 32):
    for xx in range(0, 256, 32):
        gt.paste(g, (xx, yy))
dio = Image.open("assets/village/scene/cliff_rock_dio1.png")
sdv = Image.open("assets/village/scene/cliff_rock_sdv1.png")
strip = Image.new("RGB", (256 * 4, 256))
strip.paste(gt, (0, 0))
strip.paste(dio.crop((64, 64, 320, 320)), (256, 0))
strip.paste(sdv.crop((64, 64, 320, 320)), (512, 0))
strip.paste(dio.crop((100, 100, 228, 228)).resize((256, 256), Image.NEAREST), (768, 0))
strip.save("lab/_shots/cliff_ref_styles.png")
print("OK dio+sdv")