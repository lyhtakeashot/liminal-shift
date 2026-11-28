# -*- coding: utf-8 -*-
"""崖面 G：**按像素画的方式做**——128×128 逻辑画布，1~3 格团簇，5 阶色，最近邻放大 4 倍。

用户的批评（m04598）：「视觉上看着精度不对…32px 的游戏你这纹理是多少精度的？看起来太细腻了，
而且需要有噪点看起来才不像是默认的材质贴图」。

对。前面几版都是 512 画布上逐像素撒噪点 = **高清噪点**，1:1 贴到画面里就是"默认材质球"，
因为像素画的高频必须由**同色团簇**构成，而不是逐像素抖动。

做法：
  · 逻辑画布 128×128（每格 = 屏幕 4px），所有细节都在这个尺度上做，最后 NEAREST ×4 → 512
  · 5 阶色（亮度 96→150，跨度 54），色相暖灰偏赭（h≈38°，s≈0.30）
  · 噪声用"团簇"：先生成 1 格噪点，再做 3×3 众数滤波 2 次 ⇒ 团簇 2~4 格（屏幕 8~16px）
  · 再叠一层 1 格暗点做"碎石渣"，密度 ~7%（像素画要有零散单像素才像手绘）
  · 少量 1 格宽、10~30 格的断续裂缝
"""
import random
from PIL import Image

M = 128                      # 逻辑画布
SCALE = 4                    # 最近邻放大
# 暖灰偏赭 5 阶
T = [(96, 86, 68), (108, 97, 76), (121, 109, 86), (134, 121, 96), (147, 133, 106)]


def mode_filter(grid, passes=2):
    for _ in range(passes):
        out = [[0] * M for _ in range(M)]
        for y in range(M):
            for x in range(M):
                cnt = {}
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        v = grid[(y + dy) % M][(x + dx) % M]
                        cnt[v] = cnt.get(v, 0) + 1
                best = max(cnt.items(), key=lambda kv: (kv[1], -abs(kv[0] - 2)))
                out[y][x] = best[0]
        grid = out
    return grid


def make(seed):
    rnd = random.Random(seed)
    g = [[0] * M for _ in range(M)]
    # 低频底：让明暗有区域感（否则是纯噪声）
    for _ in range(14):
        cx = rnd.randrange(M)
        cy = rnd.randrange(M)
        rad = rnd.randint(18, 44)
        sgn = rnd.choice((-1, 1))
        for dy in range(-rad, rad + 1):
            y = (cy + dy) % M
            span = int((rad * rad - dy * dy) ** 0.5)
            if span <= 0:
                continue
            for dx in range(-span, span + 1):
                x = (cx + dx) % M
                w = 1.0 - (dx * dx + dy * dy) / float(rad * rad)
                g[y][x] += sgn * w * 1.4
    # 逐格噪点
    for y in range(M):
        for x in range(M):
            g[y][x] += rnd.uniform(-1.0, 1.0)
    # 量化到 5 阶，再众数滤波 → 团簇
    q = [[max(0, min(4, int(round(2 + g[y][x] * 0.9)))) for x in range(M)] for y in range(M)]
    q = mode_filter(q, 2)
    # 碎石渣：零散单格暗点
    for _ in range(int(M * M * 0.05)):
        x = rnd.randrange(M)
        y = rnd.randrange(M)
        q[y][x] = max(0, q[y][x] - 1)
    # 断续裂缝（1 格宽，顺着竖直走）
    for _ in range(16):
        x = rnd.randrange(M)
        y = rnd.randrange(M)
        ln = rnd.randint(10, 34)
        for i in range(ln):
            if rnd.random() < 0.30:
                continue
            xx = (x + rnd.choice((-1, 0, 0, 0))) % M
            yy = (y + i) % M
            q[yy][xx] = 0
    img = Image.new("RGB", (M, M))
    px = img.load()
    for y in range(M):
        for x in range(M):
            px[x, y] = T[q[y][x]]
    return img.resize((M * SCALE, M * SCALE), Image.NEAREST)


for i in range(1, 5):
    make(20261128 + i * 577).save("assets/village/scene/cliff_rock_g%d.png" % i)

g0 = Image.open("assets/village/scene/ground_a1_tiles.png").convert("RGB")
gt = Image.new("RGB", (256, 256))
for yy in range(0, 256, 32):
    for xx in range(0, 256, 32):
        gt.paste(g0, (xx, yy))
gg = Image.open("assets/village/scene/cliff_rock_g1.png")
strip = Image.new("RGB", (256 * 4, 256))
strip.paste(gt, (0, 0))
strip.paste(gg.crop((128, 128, 384, 384)), (256, 0))
strip.paste(gg.crop((128, 128, 192, 192)).resize((256, 256), Image.NEAREST), (512, 0))
combo = Image.new("RGB", (1024, 1024))
for k in range(4):
    combo.paste(Image.open("assets/village/scene/cliff_rock_g%d.png" % (k + 1)), ((k % 2) * 512, (k // 2) * 512))
strip.paste(combo.crop((200, 200, 456, 456)), (768, 0))
strip.save("lab/_shots/cliff_style_G.png")
print("OK G")