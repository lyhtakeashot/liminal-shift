"""崖面岩类：闪长岩为主体，偶见花岗岩/凝灰岩/板岩斑块，斑块边缘灰阶过渡。

用户的两次否决给了两条硬约束（m04809）：
1. 「不是在闪长岩期间加点过渡岩石后再出现花岗岩凝灰岩，而不是重新给全部岩石
   种类划分边界」—— 主体必须是闪长岩，别的岩类是**斑块**，不是平行岩层。
2. 上一版斑块是"圆斑 + 一圈亮点"，读起来像霉斑。这一版改成：
   混合后在**同一套灰阶**里量化，边缘自然落到中间几档，没有亮环。

闪长岩的正确形态也不是迷彩大斑：真实闪长岩是浅灰底 + 细碎黑白斑点。
所以降低低频起伏幅度、把斑点做小做密。
"""

import os
import sys

import numpy as np
from PIL import Image

S = 128
OUT = 512
DIRT = os.path.join("assets", "village", "scene")
SHOT = os.path.join("lab", "_shots")

DIORITE = [(140, 140, 136), (152, 152, 147), (164, 163, 157), (176, 175, 168), (188, 187, 179)]
GRANITE = [(146, 118, 112), (160, 130, 124), (172, 142, 135), (184, 154, 146), (196, 166, 157)]
TUFF = [(102, 102, 92), (114, 114, 103), (126, 125, 112), (138, 137, 122), (150, 148, 132)]
SLATE = [(116, 123, 130), (128, 135, 142), (140, 147, 154), (152, 159, 166), (164, 171, 178)]


def value_noise(size, period, octaves, seed):
    acc = np.zeros((size, size), dtype=np.float32)
    amp, total = 1.0, 0.0
    for o in range(octaves):
        n = max(2, int(period / (2 ** o)))
        rng = np.random.default_rng(seed + o * 977)
        grid = rng.random((n, n)).astype(np.float32)
        xs = np.linspace(0, n, size, endpoint=False)
        ys = np.linspace(0, n, size, endpoint=False)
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


def quantize(rgb, ramp):
    """把浮点 RGB 按亮度量化到 5 档色板 —— 保证整张瓦只有 5 种颜色。"""
    lum = rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114
    lo, hi = np.percentile(lum, 4), np.percentile(lum, 96)
    t = np.clip((lum - lo) / max(1e-6, hi - lo), 0, 1)
    idx = np.clip((t * 4.999).astype(int), 0, 4)
    out = np.zeros((S, S, 3), dtype=np.uint8)
    for i, c in enumerate(ramp):
        out[idx == i] = c
    return out


def speckle(img, ramp, seed, p_dark=0.07, p_light=0.05):
    rng = np.random.default_rng(seed)
    for color, prob in ((ramp[0], p_dark), (ramp[4], p_light)):
        m = np.zeros((S, S), dtype=bool)
        cells = rng.random((S, S)) < prob * 0.55
        # 一半是单像素，一半是 2×2 团
        singles = cells & (rng.random((S, S)) < 0.5)
        m |= singles
        pairs = cells & ~singles
        m |= pairs
        m[1:, :] |= pairs[:-1, :]
        m[:, 1:] |= pairs[:, :-1]
        img[m] = color
    return img


def rock_base(ramp, seed, wobble_amp=0.10):
    """低频起伏只做很轻的明暗（±10%），主体靠斑点构成石质。"""
    field = value_noise(S, period=20, octaves=3, seed=seed)
    lo, hi = np.percentile(field, 5), np.percentile(field, 95)
    t = np.clip((field - lo) / max(1e-6, hi - lo), 0, 1)
    shade = 0.5 + (t - 0.5) * wobble_amp * 2.0
    rgb = np.zeros((S, S, 3), dtype=np.float32)
    mid = np.array(ramp[2], dtype=np.float32)
    rgb[:] = mid[None, None, :] * (1.0 + (shade - 0.5)[..., None] * 1.0)
    rgb = np.clip(rgb, 0, 255)
    return quantize(rgb, ramp)


def blend_patch(base_img, base_ramp, rock_ramp, seed, cx, cy, r):
    """圆斑 + 噪声扰动轮廓，混合后量化回 base_ramp 的灰阶。"""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    wob = value_noise(S, period=9, octaves=4, seed=seed + 51)
    dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) + (wob - 0.5) * (r * 0.55)
    band = 7.0
    a = np.clip((r - dist) / band, 0.0, 1.0)          # 1=岩斑, 0=底色
    # 抖动阈值：让过渡带是碎的不是渐隐
    noise = rng.random((S, S)).astype(np.float32)
    a = (a > noise).astype(np.float32) * 0.85 + a * 0.15

    rock = rock_base(rock_ramp, seed + 3)
    mixed = base_img.astype(np.float32) * (1 - a[..., None]) + rock.astype(np.float32) * a[..., None]
    out = quantize(np.clip(mixed, 0, 255), base_ramp)
    # 斑块内部换成自己的色板（不跟底色板混，否则花岗岩的红会被灰吃掉）
    core = dist < (r - band)
    rock_q = quantize(rock.astype(np.float32), rock_ramp)
    out[core] = rock_q[core]
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    base = rock_base(DIORITE, 20261128)
    base = speckle(base, DIORITE, 11)

    tiles = [("v1_diorite", base)]
    specs = [("v2_granite", GRANITE, 101, 88, 40), ("v3_tuff", TUFF, 202, 40, 86),
             ("v4_slate", SLATE, 303, 78, 34)]
    for name, ramp, seed, cx, cy in specs:
        img = blend_patch(base, DIORITE, ramp, seed, cx, cy, 26)
        img = speckle(img, DIORITE, seed + 9, 0.03, 0.02)
        tiles.append((name, img))

    for i, (name, img) in enumerate(tiles, start=1):
        big = Image.fromarray(img, "RGB").resize((OUT, OUT), Image.NEAREST)
        big.save(os.path.join(DIRT, "cliff_rock_v%d.png" % i))
        big.save(os.path.join(SHOT, "rock_%s.png" % name))
        print("OK", name, big.size)


if __name__ == "__main__":
    main()