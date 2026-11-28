# -*- coding: utf-8 -*-
"""断崖岩面：512×512 无缝大瓦（周期 16 格）。

为什么推翻 32×32 方案：问题不在"精度小"，在**周期短**。
32px 的瓦铺在一条 200 格长、2 格厚的连续崖面上，一屏能看到 40 个重复单元，
眼睛 0.2 秒就认出花纹循环 —— 这跟 Minecraft 的石头不冲突：
MC 的石头也是 16×16 的噪点，但它贴在**立方体面上**，一个面一个面地看，
而且有面法线光照、相邻方块的明暗差、边缘 AO。我们是一条平的 2D 色带，
没有光照也没有深度，只剩"贴图本身"可看，所以周期必须长。

做法：
- 值为噪声（value noise），4 个八度，全部按 512 取模保证**四边无缝**；
- 量化到 6 阶冷灰，保持像素感（不做渐变）；
- 几条竖向水痕 + 短裂缝，全部 wrap 处理；
- 对比度压住：最亮和最暗只差约 30 级，靠形状（崖带厚度、崖顶草沿、崖脚影）立起来。
- **不要叠 sin 层理**：sin 在瓦接缝处不闭合，实测留 SEAM_MAXDELTA=10 的硬缝。
"""
import math
import random
from PIL import Image

N = 1024
TONES = [(62, 64, 60), (69, 71, 66), (76, 78, 73), (83, 85, 80), (89, 91, 85), (96, 98, 92)]
random.seed(20261128)


def _lattice(size):
    return [[random.random() for _ in range(size)] for _ in range(size)]


def _value_noise(size, lattice, x, y):
    gx = x / size * len(lattice)
    gy = y / size * len(lattice)
    x0 = int(math.floor(gx)) % len(lattice)
    y0 = int(math.floor(gy)) % len(lattice)
    x1 = (x0 + 1) % len(lattice)
    y1 = (y0 + 1) % len(lattice)
    tx = gx - math.floor(gx)
    ty = gy - math.floor(gy)
    tx = tx * tx * (3 - 2 * tx)
    ty = ty * ty * (3 - 2 * ty)
    a = lattice[y0][x0] * (1 - tx) + lattice[y0][x1] * tx
    b = lattice[y1][x0] * (1 - tx) + lattice[y1][x1] * tx
    return a * (1 - ty) + b * ty


lat8 = _lattice(8)
lat16 = _lattice(16)
lat32 = _lattice(32)
lat64 = _lattice(64)
lat128 = _lattice(128)

img = Image.new("RGB", (N, N))
px = img.load()

for y in range(N):
    for x in range(N):
        v = (_value_noise(N, lat8, x, y) * 0.10
             + _value_noise(N, lat16, x, y) * 0.15
             + _value_noise(N, lat32, x, y) * 0.25
             + _value_noise(N, lat64, x, y) * 0.25
             + _value_noise(N, lat128, x, y) * 0.25)
        idx = max(0, min(len(TONES) - 1, int(v * len(TONES))))
        px[x, y] = TONES[idx]

for _ in range(100):
    x0 = random.randrange(N)
    y0 = random.randrange(N)
    ln = random.randint(40, 160)
    w = random.randint(2, 4)
    for i in range(ln):
        y = (y0 + i) % N
        for dx in range(w):
            x = (x0 + dx) % N
            r, g, b = px[x, y]
            px[x, y] = (int(r * 0.90), int(g * 0.90), int(b * 0.90))
    for _ in range(random.randint(1, 3)):
        yb = (y0 + random.randrange(ln)) % N
        for i in range(random.randint(4, 14)):
            y = (yb + i) % N
            for dx in range(w):
                x = (x0 + dx) % N
                r, g, b = px[x, y]
                px[x, y] = (min(255, int(r * 1.08)), min(255, int(g * 1.08)), min(255, int(b * 1.08)))

for _ in range(160):
    x0 = random.randrange(N)
    y0 = random.randrange(N)
    ln = random.randint(6, 18)
    dx = random.choice((-1, 0, 0, 1))
    dy = random.choice((1, 1, 0))
    for i in range(ln):
        x = (x0 + dx * i) % N
        y = (y0 + dy * i) % N
        r, g, b = px[x, y]
        px[x, y] = (int(r * 0.78), int(g * 0.78), int(b * 0.78))

img.save("assets/village/scene/cliff_rock_big.png")

d = img.load()
mx = 0
for y in range(N):
    for c in range(3):
        mx = max(mx, abs(d[0, y][c] - d[N - 1, y][c]))
for x in range(N):
    for c in range(3):
        mx = max(mx, abs(d[x, 0][c] - d[x, N - 1][c]))
vals = [d[x, y] for y in range(0, N, 7) for x in range(0, N, 7)]
lum = [0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2] for c in vals]
print("SEAM_MAXDELTA=%d  LUM min=%.1f max=%.1f spread=%.1f"
      % (mx, min(lum), max(lum), max(lum) - min(lum)))

T = 2
tile = img.resize((N * T, N * T), Image.NEAREST)
prev = Image.new("RGB", (N * T * 2, N * T * 2))
prev.paste(tile, (0, 0))
prev.paste(tile, (N * T, 0))
prev.paste(tile, (0, N * T))
prev.paste(tile, (N * T, N * T))
prev.save("lab/_shots/cliff_big_preview.png")
print("OK %dx%d preview %s" % (N, N, str(prev.size)))
