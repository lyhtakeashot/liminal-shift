# -*- coding: utf-8 -*-
"""断崖岩面瓦 v5：冷灰岩石，**Voronoi 小碎面**（不是砌块）。

两次翻车的原因记在这，别再回头：
- v3 底色是暖棕 `(74,66,48)` = 土的色相 ⇒ 一眼土坡（用户：「一场大雨就流失殆尽」）。
- v4 换成冷灰但用「行 × 块」砌面 ⇒ 32px 瓦平铺后块状图案每 32px 出现一次，
  比土坡更像砖墙。

结论：**单块 32px 瓦上任何大于 6px 的规则形状都会变成节拍器**。
所以这一版用 Voronoi 碎面（自由多边形、边长 4~9px、环面生成），
眼睛锁不住周期；边缘压暗当成碎石的缝隙，面内轻微抖动当粗糙感。
"""
import random
from PIL import Image

random.seed(31)
S = 32
OUT = "assets/village/scene/cliff_rock.png"

# 冷灰岩石 5 阶（冷、略橄榄；整体明度低于草地，进场景里才像"石壁"）
PAL = [
    (58, 59, 56),
    (68, 69, 65),
    (78, 79, 74),
    (88, 89, 83),
    (97, 98, 91),
]


def cl(v):
    return max(0, min(255, int(v)))


def wrap_d(ax, bx):
    dx = abs(ax - bx)
    return min(dx, S - dx)


img = Image.new("RGB", (S, S))
d = img.load()

# ---- ① Voronoi 碎面：14 个种子，环面距离（左右/上下都能接） ----
N = 14
seeds = []
for _ in range(N):
    seeds.append((random.randrange(S), random.randrange(S), random.choice(PAL)))

owner = [[0] * S for _ in range(S)]
for y in range(S):
    for x in range(S):
        best, bi = 1e9, 0
        for i, (sx, sy, _c) in enumerate(seeds):
            dx = wrap_d(x, sx)
            dy = wrap_d(y, sy)
            dd = dx * dx + dy * dy
            if dd < best:
                best, bi = dd, i
        owner[y][x] = bi

for y in range(S):
    for x in range(S):
        base = seeds[owner[y][x]][2]
        n = random.uniform(0.955, 1.045)
        d[x, y] = (cl(base[0] * n), cl(base[1] * n), cl(base[2] * n))

# ---- ② 碎面边缘：上缘受光、下缘压暗，左右只微压（造"碎石接触面"） ----
for y in range(S):
    for x in range(S):
        o = owner[y][x]
        up = owner[(y - 1) % S][x]
        dn = owner[(y + 1) % S][x]
        lf = owner[y][(x - 1) % S]
        rt = owner[y][(x + 1) % S]
        r, g, b = d[x, y]
        k = 1.0
        if up != o:
            k *= 1.07
        if dn != o:
            k *= 0.92
        if lf != o:
            k *= 1.03
        if rt != o:
            k *= 0.92
        if k != 1.0:
            d[x, y] = (cl(r * k), cl(g * k), cl(b * k))

# ---- ③ 两条竖向裂缝（断开的，跨碎面） ----
for _ in range(2):
    x0 = random.randrange(S)
    for _seg in range(random.randint(2, 3)):
        y0 = random.randrange(S)
        for i in range(random.randint(3, 7)):
            yy = (y0 + i) % S
            r, g, b = d[x0 % S, yy]
            d[x0 % S, yy] = (cl(r * 0.74), cl(g * 0.74), cl(b * 0.74))

# ---- ④ 斑驳 ----
for _ in range(18):
    x, y2 = random.randrange(S), random.randrange(S)
    k = random.uniform(0.90, 0.95) if random.random() < 0.55 else random.uniform(1.06, 1.12)
    r, g, b = d[x, y2]
    d[x, y2] = (cl(r * k), cl(g * k), cl(b * k))

img.save(OUT)

# ---- 预览：6×3 平铺 + 顶部草地 ----
T = 4
GR = 10
prev = Image.new("RGB", (S * 6 * T, GR * T + S * 3 * T), (58, 62, 40))
big = img.resize((S * T, S * T), Image.NEAREST)
for ry in range(3):
    for rx in range(6):
        prev.paste(big, (rx * S * T, GR * T + ry * S * T))
for yy in range(GR * T):
    for xx in range(prev.width):
        prev.putpixel((xx, yy), (74, 80, 52) if yy < (GR - 2) * T else (96, 104, 66))
prev.save("lab/_shots/cliff_preview.png")

rgb = img.convert("RGB")
print("OK colors=%d" % len(set(list(rgb.getdata()))))