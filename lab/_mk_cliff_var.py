# -*- coding: utf-8 -*-
"""崖面 v3：完全照本作瓦片的语言做——**平涂底色 + 稀疏短划 + 极低对比**，4×512 无缝。

前两版的教训：
· 噪点场 → 与"平涂 + 稀疏短划"的草地/田地不是同一个画师
· Voronoi 大块 + 描边 → 读成拼花地砖 / 迷彩

本作地面的真实语言（见 assets/village/scene/ground_a4_tiles_l8.png）：
一个暖底色、±6 的明度起伏、以及**稀疏的 1~3px 竖向短划**。照抄它。
体积感不靠贴图，靠渲染层：崖顶亮棱 + 崖脚投影（world_view 里画）。
"""
import random
from PIL import Image

N = 512
BASE = (101, 95, 83)


def make(seed):
    rnd = random.Random(seed)
    img = Image.new("RGB", (N, N), BASE)
    px = img.load()
    # 1) 大尺度低频起伏：几个很大的柔和斑，±4，只为破掉"纯色板"
    for _ in range(7):
        cx = rnd.randrange(N)
        cy = rnd.randrange(N)
        rad = rnd.randint(90, 190)
        d = rnd.choice((-4, -3, 3, 4))
        for dy in range(-rad, rad + 1, 1):
            y = (cy + dy) % N
            span = int((rad * rad - dy * dy) ** 0.5)
            for dx in range(-span, span + 1, 1):
                x = (cx + dx) % N
                r, g, b = px[x, y]
                k = 1.0 + d / 255.0
                px[x, y] = (int(r * k), int(g * k), int(b * k))
    # 2) 稀疏短划：本作地面的标志性笔触，竖 2~4px
    for _ in range(300):
        x = rnd.randrange(N)
        y = rnd.randrange(N)
        ln = rnd.randint(2, 4)
        v = rnd.choice((-9, -7, -6, 6, 7, 9))
        for i in range(ln):
            xx = x % N
            yy = (y + i) % N
            r, g, b = px[xx, yy]
            px[xx, yy] = (max(0, min(255, r + v)), max(0, min(255, g + v)), max(0, min(255, b + v)))
    # 3) 少量水平短划（岩面的横向碎裂），比竖向少很多
    for _ in range(90):
        x = rnd.randrange(N)
        y = rnd.randrange(N)
        ln = rnd.randint(2, 3)
        v = rnd.choice((-8, -6, 6, 8))
        for i in range(ln):
            xx = (x + i) % N
            yy = y % N
            r, g, b = px[xx, yy]
            px[xx, yy] = (max(0, min(255, r + v)), max(0, min(255, g + v)), max(0, min(255, b + v)))
    return img


imgs = []
for i in range(1, 5):
    im = make(20261128 + i * 719)
    im.save("assets/village/scene/cliff_rock_v%d.png" % i)
    imgs.append(im)

big = Image.new("RGB", (N * 4, N * 2))
for by in range(2):
    for bx in range(4):
        big.paste(imgs[(bx * 3 + by * 5) % 4], (bx * N, by * N))
big.save("lab/_shots/cliff_tiled.png")
imgs[0].save("lab/_shots/cliff_v1.png")
print("OK v3 flat+dash")