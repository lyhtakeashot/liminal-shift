# -*- coding: utf-8 -*-
"""断崖瓦组 v7：4 个岩面变体 + 3 个崖顶草沿变体。

设计取向（v5/v6 的教训）：
- v3 暖棕竖纹 → 像土坡；v4 等距砌块 → 像砖墙；v5/v6 Voronoi 碎面 → 32px 下太碎，
  1:1 看成"碎石堆"，而且 4 个变体轮转仍有 128px 周期。
- 32×32 平铺要"读得清"只能靠三件事：**低对比的底色 + 竖向水痕 + 少量横向裂口**。
  大结构交给形状（崖带 2 格厚、顶面草沿），瓦本身不许抢戏。

输出：
  assets/village/scene/cliff_rock_1..4.png   岩面（底色微噪 + 竖水痕 + 横向裂口）
  assets/village/scene/cliff_lip_1..3.png    崖顶（上草下岩；2、3 号带垂下的草根）
  lab/_shots/cliff_preview.png               预览：草 2 行 + 草沿 1 行 + 岩面 2 行，8 格宽 ×4
"""
import random
from PIL import Image

S = 32
ROCK_BASE = (76, 78, 73)
ROCK_HI = (92, 94, 88)
ROCK_LO = (58, 60, 56)
STREAK = (64, 66, 62)
CRACK = (46, 48, 45)
GRASS_TOP = (126, 138, 86)
GRASS_MID = (104, 116, 72)
GRASS_DARK = (76, 88, 54)
LIP_LINE = (44, 48, 32)


def cl(v):
    return max(0, min(255, int(v)))


def mix(a, b, t):
    return (cl(a[0] + (b[0] - a[0]) * t), cl(a[1] + (b[1] - a[1]) * t), cl(a[2] + (b[2] - a[2]) * t))


def rock(seed):
    """近纯色岩面 + 极少量斑点。

    三次实测的结论：32px 的瓦在 1:1 游戏画面里，**任何规律性纹理都会暴露网格**——
    逐点噪声→雪花；2×2 块→沥青；横向层理→砌砖；竖裂隙→每 32px 一条缝。
    星露谷的崖面本身几乎是平色，靠的是**形状**（厚崖带 + 崖顶草沿 + 崖脚阴影）立起来的。
    所以这里只保留 2×2 块级别的 ±3 亮度抖动和几个 2px 斑点，平铺时看不出接缝。"""
    random.seed(seed)
    img = Image.new("RGB", (S, S))
    d = img.load()
    base = (78, 80, 75)
    for y in range(0, S, 2):
        for x in range(0, S, 2):
            n = random.choice((-4, -2, 0, 0, 0, 2, 4))
            for dy in range(2):
                for dx in range(2):
                    d[x + dx, y + dy] = (cl(base[0] + n), cl(base[1] + n), cl(base[2] + n))
    for _ in range(random.randint(4, 7)):
        x0 = random.randrange(1, S - 2)
        y0 = random.randrange(1, S - 2)
        k = random.uniform(0.86, 0.92)
        for dy in range(2):
            for dx in range(2):
                r, g, b = d[x0 + dx, y0 + dy]
                d[x0 + dx, y0 + dy] = (cl(r * k), cl(g * k), cl(b * k))
    return img
    # 横向裂口：短，2~5px，压暗两档
    for _ in range(random.randint(2, 3)):
        y0 = random.randrange(2, S - 2)
        x0 = random.randrange(S)
        ln = random.randint(2, 5)
        for i in range(ln):
            x = (x0 + i) % S
            d[x, y0] = CRACK
            r, g, b = d[x, y0 + 1]
            d[x, y0 + 1] = (cl(r * 0.88), cl(g * 0.88), cl(b * 0.88))
    # 不画「每块顶部提亮/底部压暗」——瓦本身不知道自己在崖带里的第几行，
    # 每条边都画就会变成 32px 一个的网格（v4 被否成"砖墙"就是这个原因）。
    # 顶边交给草沿瓦，底边交给崖带下沿的形状，瓦内部只负责石面质感。
    return img


def lip(seed, vines):
    """崖顶：只画草层 + 1px 投影线 + 几缕草根，**下半部分透明**。
    崖面主体由 1024 无缝大瓦负责；这里若再画一层岩面，两者的颗粒度对不上，
    接缝处会出现一条"细颗粒 vs 大斑块"的硬线（实测在 3 倍放大下非常明显）。"""
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = img.load()
    gy = 10
    for y in range(gy):
        for x in range(S):
            if y == 0:
                c = mix(GRASS_TOP, GRASS_MID, random.uniform(0, 0.55))
            elif y < gy - 3:
                c = mix(GRASS_MID, GRASS_TOP, random.uniform(0, 0.25))
            else:
                c = GRASS_DARK
            n = random.uniform(0.95, 1.05)
            d[x, y] = (cl(c[0] * n), cl(c[1] * n), cl(c[2] * n), 255)
    # 草沿底边不齐 + 投影线
    for x in range(S):
        if random.random() < 0.30:
            d[x, gy - 1] = (cl(GRASS_DARK[0] * 0.80), cl(GRASS_DARK[1] * 0.80), cl(GRASS_DARK[2] * 0.80), 255)
            d[x, gy] = (LIP_LINE[0], LIP_LINE[1], LIP_LINE[2], 190)
        else:
            d[x, gy] = (LIP_LINE[0], LIP_LINE[1], LIP_LINE[2], 150)
        d[x, gy + 1] = (0, 0, 0, 46)   # 草在岩面上的淡影
    for _ in range(vines):
        x0 = random.randrange(S)
        ln = random.randint(4, 8)
        for i in range(ln):
            y = gy + 1 + i
            if y >= S:
                break
            a = 255 if i < 2 else 200
            k = 0.95 if i == 0 else random.uniform(0.72, 0.88)
            d[x0, y] = (cl(GRASS_DARK[0] * k), cl(GRASS_DARK[1] * k), cl(GRASS_DARK[2] * k), a)
    return img


for i in range(1, 5):
    rock(i * 17).save("assets/village/scene/cliff_rock_%d.png" % i)
lips = [lip(501, 0), lip(502, 2), lip(503, 1)]
for i, im in enumerate(lips, 1):
    im.save("assets/village/scene/cliff_lip_%d.png" % i)

# ---- 预览：草 2 行 + 草沿 1 行 + 岩面 2 行，8 格宽，4 倍 ----
T = 4
COLS = 8
GW = S * COLS
H = S * 2 + S + S * 2
prev = Image.new("RGB", (GW * T, H * T), (0, 0, 0))
# 上方草地（用底色代替，只为对照）
for y in range(S * 2 * T):
    for x in range(GW * T):
        prev.putpixel((x, y), mix(GRASS_MID, GRASS_DARK, (y / (S * 2 * T)) * 0.5))
rots = [rock(17), rock(34), rock(51), rock(68)]
for c in range(COLS):
    x = c * S * T
    lp = lips[c % 3]
    prev.paste(lp.resize((S * T, S * T), Image.NEAREST), (x, S * 2 * T))
    for row in range(2):
        rk = rots[(c * 3 + row) % 4]
        prev.paste(rk.resize((S * T, S * T), Image.NEAREST), (x, (S * 2 + S + row * S) * T))
prev.save("lab/_shots/cliff_preview.png")
print("OK rocks=4 lips=3 preview=%dx%d" % prev.size)