# -*- coding: utf-8 -*-
"""岩壁瓦 v3：**竖向柱状劈理**（不是横向层理）。

为什么改：v2 用等距横向层理 + 规则竖缝，平铺后读成「砖砌墙」，
原因是水平层界等距 = 灰缝，竖缝对齐成行 = 砌块。
真实岩面的第一眼特征是**竖柱**（节理把岩体分成一根根），横向裂缝短而断续。

约束：这块瓦在游戏里按 polygon 平铺，**横竖两个方向都重复**，
所以不能有「顶部亮线/底部暗带」这类单向渐变（会让 2 格高的崖带每隔 32px 出现一条横纹）。
可平铺做法：列宽在 32 内自洽、裂缝不跨边界、噪声用取模坐标。
"""
import random
from PIL import Image

random.seed(11)
S = 32
BASE = (74, 66, 48)          # 与地面 a4 采样一致
OUT = "assets/village/scene/cliff_rock.png"


def cl(v):
    return max(0, min(255, int(v)))


img = Image.new("RGB", (S, S))
d = img.load()

# ---- ① 竖柱：不等宽，自洽铺满 32（最后一根吸收余量，保证左右接缝自然）----
cols = []
x = 0
while x < S - 6:
    w = random.randint(4, 9)
    if x + w > S - 4:
        w = S - x
    cols.append((x, w))
    x += w
if cols[-1][0] + cols[-1][1] < S:
    cols.append((cols[-1][0] + cols[-1][1], S - cols[-1][0] - cols[-1][1]))

col_shade = []
for i, (_, w) in enumerate(cols):
    # 相邻柱明暗要拉开，但不能一个亮一个黑
    col_shade.append(random.uniform(0.70, 1.24))
for i in range(len(cols)):
    # 每根柱顶部/底部各有一块略暗的收头（岩石受风化处颜色深）
    pass

for ci, (cx, cw) in enumerate(cols):
    k0 = col_shade[ci]
    # 柱内竖向分两段：上段略亮（受光），下段略暗，段界不齐
    split = random.randint(11, 21)
    for x in range(cx, cx + cw):
        for y in range(S):
            seg = 1.03 if y < split else 0.94
            n = random.uniform(0.95, 1.05)
            k = k0 * seg * n
            d[x, y] = (cl(BASE[0] * k), cl(BASE[1] * k), cl(BASE[2] * k))

# ---- ② 柱缝：**断成 2~3 段**，不留一条通高直线 ----
# 关键：一块 32px 瓦每 32px 重复一次，任何"通高的强线"都会变成节拍器。
# 断缝之后眼睛拼不出周期，重复感大幅下降。
for ci, (cx, cw) in enumerate(cols):
    if ci == 0:
        continue
    hard = random.random() < 0.5
    for _seg in range(random.randint(2, 3)):
        y0 = random.randrange(S)
        ln = random.randint(6, 14)
        for i in range(ln):
            yy = (y0 + i) % S
            x = cx % S
            r, g, b = d[x, yy]
            k = (0.52 if hard else 0.72) * random.uniform(0.96, 1.04)
            d[x, yy] = (cl(r * k), cl(g * k), cl(b * k))

# ---- ③ 横向断续裂缝：短、不跨边界、不重复同一行 ----
for _ in range(5):
    ln = random.randint(3, 7)
    x0 = random.randrange(0, S - ln)
    y0 = random.randrange(S)
    for i in range(ln):
        x = x0 + i
        y = (y0 + (1 if random.random() < 0.15 else 0)) % S
        r, g, b = d[x % S, y]
        d[x % S, y] = (cl(r * 0.60), cl(g * 0.60), cl(b * 0.60))

# ---- ④ 斑驳：暗点／亮点，破掉纯色块的平 ----
for _ in range(14):
    x, y = random.randrange(S), random.randrange(S)
    k = random.uniform(0.62, 0.82) if random.random() < 0.6 else random.uniform(1.20, 1.45)
    r, g, b = d[x, y]
    d[x, y] = (cl(r * k), cl(g * k), cl(b * k))

img.save(OUT)

# ---- 预览：六列 × 三行平铺 + 一条草地顶边做上下文 ----
TILE = 4
TOP_GRASS = 10
prev = Image.new("RGB", (S * 6 * TILE, TOP_GRASS * TILE + S * 3 * TILE), (58, 62, 40))
big = img.resize((S * TILE, S * TILE), Image.NEAREST)
for ry in range(3):
    for rx in range(6):
        prev.paste(big, (rx * S * TILE, TOP_GRASS * TILE + ry * S * TILE))
# 崖顶：一条 2px 亮线（草沿的受光）+ 上方草地
for y in range(TOP_GRASS * TILE):
    for x in range(prev.width):
        if y < (TOP_GRASS - 2) * TILE:
            prev.putpixel((x, y), (74, 80, 52))
        else:
            prev.putpixel((x, y), (96, 104, 66))
prev.save("lab/_shots/cliff_preview.png")

rgb = img.convert("RGB")
cols_n = len(set(rgb.getdata()))
print("OK colors=%d cols=%s" % (cols_n, [w for _, w in cols]))