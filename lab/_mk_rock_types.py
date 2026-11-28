"""四种岩石类型的崖面瓦（512×512，无缝）。

为什么是"类型"而不是"噪声变体"：
上一版 4 张变体只是同一张闪长岩换了随机种子，铺开后每 16 格换一次，
颜色一模一样 ⇒ 用户的原话是"和没有变体一样没差别"。
这一版让每种岩类有自己的**色相与明度**（闪长岩灰白 / 花岗岩偏红 /
凝灰岩暗橄榄灰 / 板岩蓝灰），相邻 16 格方块一眼能看出换了石头。

做法：128×128 逻辑画布（像素画的粒度）→ NEAREST ×4 = 512。
像素画的高频必须由同色团簇构成；512 画布逐像素撒噪点在 32px 的游戏里
就是"默认材质球"。
"""

import os
import sys

import numpy as np
from PIL import Image

S = 128          # 逻辑画布
OUT = 512        # 输出
RNG = np.random.default_rng(20261128)


def value_noise(period, octaves, seed):
    """周期值噪声：网格按模取索引，保证四边无缝。"""
    acc = np.zeros((S, S), dtype=np.float32)
    amp = 1.0
    total = 0.0
    for o in range(octaves):
        n = max(2, int(period / (2 ** o)))
        rng = np.random.default_rng(seed + o * 977)
        grid = rng.random((n, n)).astype(np.float32)
        xs = np.linspace(0, n, S, endpoint=False)
        ys = np.linspace(0, n, S, endpoint=False)
        x0 = np.floor(xs).astype(int)
        y0 = np.floor(ys).astype(int)
        fx = (xs - x0).astype(np.float32)
        fy = (ys - y0).astype(np.float32)
        fx = fx * fx * (3 - 2 * fx)
        fy = fy * fy * (3 - 2 * fy)
        x1 = (x0 + 1) % n
        y1 = (y0 + 1) % n
        g00 = grid[np.ix_(y0, x0)]
        g01 = grid[np.ix_(y0, x1)]
        g10 = grid[np.ix_(y1, x0)]
        g11 = grid[np.ix_(y1, x1)]
        top = g00 * (1 - fx)[None, :] + g01 * fx[None, :]
        bot = g10 * (1 - fx)[None, :] + g11 * fx[None, :]
        acc += (top * (1 - fy)[:, None] + bot * fy[:, None]) * amp
        total += amp
        amp *= 0.55
    return acc / total


ROCKS = [
    # name, ramp(5 阶，暗→亮), 暗斑点色, 亮斑点色
    ("diorite", [(138, 138, 134), (152, 152, 146), (166, 165, 158), (180, 179, 171), (194, 193, 185)],
     (108, 108, 104), (214, 213, 206)),
    ("granite", [(146, 116, 110), (162, 130, 122), (176, 144, 134), (188, 158, 146), (200, 172, 159)],
     (110, 82, 78), (222, 198, 186)),
    ("tuff", [(98, 98, 88), (110, 110, 99), (122, 121, 108), (134, 133, 118), (148, 146, 130)],
     (74, 74, 66), (170, 168, 150)),
    ("slate", [(112, 119, 126), (124, 131, 138), (136, 143, 150), (150, 157, 164), (164, 171, 178)],
     (88, 94, 100), (188, 194, 200)),
]


def build(name, ramp, dark, light):
    base = value_noise(period=16, octaves=4, seed=hash(name) % 10000)
    # 归一到 0..1 并轻微抬对比，量化成 5 阶
    lo, hi = np.percentile(base, 6), np.percentile(base, 94)
    t = np.clip((base - lo) / max(1e-6, hi - lo), 0, 1)
    idx = np.clip((t * 4.999).astype(int), 0, 4)

    img = np.zeros((S, S, 3), dtype=np.uint8)
    for i, c in enumerate(ramp):
        img[idx == i] = c

    # 团簇斑点：2~3 格同色块，比逐像素噪声更像石头
    for (color, prob) in ((dark, 0.075), (light, 0.035)):
        mask = np.zeros((S, S), dtype=bool)
        cells = RNG.random((S // 2, S // 2)) < prob
        for y in range(S // 2):
            for x in range(S // 2):
                if cells[y, x]:
                    h = 1 + (1 if RNG.random() < 0.35 else 0)
                    w = 1 + (1 if RNG.random() < 0.35 else 0)
                    mask[y * 2:y * 2 + h * 2, x * 2:x * 2 + w * 2] = True
        img[mask] = color

    # 几条断续裂缝：沿噪声等值线取极窄的一段
    crack = (base > np.percentile(base, 88)) & (base < np.percentile(base, 89.2))
    img[crack] = ramp[0]

    out = Image.fromarray(img, "RGB").resize((OUT, OUT), Image.NEAREST)
    out.save(os.path.join("assets/village/scene", "cliff_rock_v%d.png" % (ROCKS.index((name, ramp, dark, light)) + 1)))
    out.save(os.path.join("lab/_shots", "rock_%s.png" % name))
    print("OK", name, out.size)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for r in ROCKS:
        build(*r)