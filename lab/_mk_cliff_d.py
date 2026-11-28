# -*- coding: utf-8 -*-
"""崖面候选 D：暖灰 6 阶 + 2~4px 团块噪声 + 深色裂隙。

A（大块面）/B（层理）/C（块面+碎石）三种都试过，共同毛病：
**块内是纯色**，而本项目草地/田地的像素有 10% 以上是小笔触 ⇒ 大平涂块在画面里像拼贴纸。

D 反过来：放弃"大块结构"，学 Minecraft 的石头语言——**多阶 + 短程团块噪声**，
但把色相/饱和度/亮度对齐本作地面（h≈36°, s≈0.30, lum≈101，对比带 20~25）。
团块尺度取 2~4px：这是 32px 瓦上"看得出颗粒、看不出格子"的甜点。
"""
import random
from PIL import Image

N = 512
# 暖灰 6 阶（亮度 78→124，跨度 46，比地面宽一点，因为崖面要压得住暗部）
T = [(78, 69, 53), (88, 78, 61), (98, 88, 69), (108, 97, 76), (118, 106, 84), (128, 116, 92)]


def make(seed):
    rnd = random.Random(seed)
    img = Image.new("RGB", (N, N))
    px = img.load()

    # 1) 底层：低频大起伏（±1 阶），别让它变成纯噪声
    field = [[0.0] * N for _ in range(N)]
    for _ in range(26):
        cx = rnd.randrange(N)
        cy = rnd.randrange(N)
        rad = rnd.randint(60, 160)
        sgn = rnd.choice((-1.0, 1.0))
        for dy in range(-rad, rad + 1):
            y = (cy + dy) % N
            span = int((rad * rad - dy * dy) ** 0.5)
            if span <= 0:
                continue
            for dx in range(-span, span + 1):
                x = (cx + dx) % N
                field[y][x] += sgn * (1.0 - (dx * dx + dy * dy) / float(rad * rad))

    # 2) 团块噪声：2~4px 的圆点，每个 ±1 阶 —— MC 石头的颗粒语言
    for _ in range(26000):
        cx = rnd.randrange(N)
        cy = rnd.randrange(N)
        rad = rnd.choice((1, 1, 2, 2, 2, 3))
        sgn = rnd.choice((-1.0, -1.0, 1.0, 1.0))
        for dy in range(-rad, rad + 1):
            for dx in range(-rad, rad + 1):
                if dx * dx + dy * dy > rad * rad:
                    continue
                x = (cx + dx) % N
                y = (cy + dy) % N
                field[y][x] += sgn * rnd.uniform(0.5, 1.4)

    # 3) 量化到 6 阶，并把极值往中间收（避免大面积纯黑/纯白）
    for y in range(N):
        for x in range(N):
            v = 2.5 + field[y][x] * 0.62
            idx = int(v)
            idx = max(0, min(len(T) - 1, idx))
            px[x, y] = T[idx]

    # 4) 深色裂隙：断续竖线，穿过整个瓦，给"崖壁往下裂"的方向感
    for _ in range(9):
        x = rnd.randrange(N)
        y0 = rnd.randrange(N)
        ln = rnd.randint(180, 460)
        for i in range(ln):
            if rnd.random() < 0.22:
                continue
            xx = (x + rnd.choice((-1, 0, 0, 0))) % N
            yy = (y0 + i) % N
            px[xx, yy] = T[0]
            if rnd.random() < 0.35:
                px[(xx + 1) % N, yy] = T[1]
    return img


imgs = []
for i in range(1, 5):
    im = make(20261128 + i * 131)
    im.save("lab/_shots/cliff_cand_D%d.png" % i)
    imgs.append(im)

# 对照条：草坪 | D1 | D1 放大 2× | D1+D2 拼贴
g = Image.open("assets/village/scene/ground_a1_tiles.png").convert("RGB")
gt = Image.new("RGB", (256, 256))
for yy in range(0, 256, 32):
    for xx in range(0, 256, 32):
        gt.paste(g, (xx, yy))
strip = Image.new("RGB", (256 * 4, 256))
strip.paste(gt, (0, 0))
strip.paste(imgs[0].crop((64, 64, 320, 320)), (256, 0))
strip.paste(imgs[0].crop((64, 64, 192, 192)).resize((256, 256), Image.NEAREST), (512, 0))
combo = Image.new("RGB", (512, 512))
combo.paste(imgs[0], (0, 0))
combo.paste(imgs[1], (256, 0))
combo.paste(imgs[2], (0, 256))
combo.paste(imgs[3], (256, 256))
combo = combo.crop((96, 96, 416, 416)).resize((256, 256))
strip.paste(combo, (768, 0))
strip.save("lab/_shots/cliff_style_D.png")
print("OK D")