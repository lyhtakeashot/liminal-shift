"""崖面瓦：32×32 可平铺，1px 颗粒 —— 和地面瓦同一套网格。

用户 m04890 的要求：
1. 「先把最小单位格做好」—— 之前用 512 大瓦 + 128 逻辑画布 ×4，等于
   每 4px 才有一个"像素"，比地面瓦粗 4 倍，跟世界不在同一套网格上。
2. 「过渡层先不做」—— 这一版只出**闪长岩**，不做斑块、不做岩类切换。
3. 主体仍是闪长岩（浅灰 + 细碎黑白斑点）。

所以：画布就是 32×32，1 像素 = 1 屏幕像素，与 assets/village/scene/ground_*.png 一致。
"""

import os
import sys

import numpy as np
from PIL import Image

S = 32
DIRT = os.path.join("assets", "village", "scene")
SHOT = os.path.join("lab", "_shots")

# 闪长岩：浅灰底，暗/亮斑点都在 1px 级
BASE = (150, 150, 145)
DARK = (118, 118, 114)
DARKER = (102, 102, 99)
LIGHT = (176, 175, 168)
LIGHTER = (192, 191, 183)


def periodic_noise(n, period, seed):
    """32×32 网格上的周期噪声：四边按模取索引，保证可平铺。"""
    rng = np.random.default_rng(seed)
    grid = rng.random((period, period)).astype(np.float32)

    coord = np.arange(n, dtype=np.float32) * period / n
    i0 = np.floor(coord).astype(int) % period
    i1 = (i0 + 1) % period
    frac = coord - np.floor(coord)
    frac = frac * frac * (3 - 2 * frac)

    top = grid[np.ix_(i0, i0)] * (1 - frac)[None, :] + grid[np.ix_(i0, i1)] * frac[None, :]
    bot = grid[np.ix_(i1, i0)] * (1 - frac)[None, :] + grid[np.ix_(i1, i1)] * frac[None, :]
    return top * (1 - frac)[:, None] + bot * frac[:, None]


def make_tile(seed, tone_shift=0, dens=1.0):
    # 团块结构：周期 8（=4px 一团），只用来决定"哪片偏暗"
    lump = periodic_noise(S, 8, seed)
    lo, hi = np.percentile(lump, 10), np.percentile(lump, 90)
    t = np.clip((lump - lo) / max(1e-6, hi - lo), 0, 1)

    img = np.zeros((S, S, 3), dtype=np.uint8)
    img[:, :] = BASE
    # 三档明暗（0.86 / 1.00 / 1.13）＋交界处抖一格：
    # 全连续渐变在 32px 下会糊成噪点，三档才读得出"石头的块面"。
    shade = np.where(t < 0.38, 0.86, np.where(t < 0.72, 1.0, 1.13))
    edge = (np.abs(t - 0.38) < 0.05) | (np.abs(t - 0.72) < 0.05)
    dither = np.random.default_rng(seed + 5).random((S, S)) < 0.5
    shade = np.where(edge & dither, np.roll(shade, 1, axis=0), shade)
    rgb = np.array(BASE, dtype=np.float32)[None, None, :] * shade[..., None]
    rgb = np.clip(rgb + tone_shift, 0, 255)
    img[:] = rgb.astype(np.uint8)

    rng = np.random.default_rng(seed + 91)
    # 斑点只做点缀：暗 5% / 亮 3.5%，单像素为主，少量 2px 连块
    for color, prob in ((DARK, 0.05 * dens), (LIGHT, 0.035 * dens)):
        m = rng.random((S, S)) < prob
        grow = rng.random((S, S)) < 0.22
        m[1:, :] |= (m[:-1, :] & grow[:-1, :])
        img[m] = color
    return img


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    tiles = []
    for i in range(4):
        tiles.append(make_tile(1000 + i * 7, tone_shift=(i - 1.5) * 4.0))
    for i, img in enumerate(tiles, start=1):
        im = Image.fromarray(img, "RGB")
        im.save(os.path.join(DIRT, "cliff_rock_v%d.png" % i))
        print("OK cliff_rock_v%d.png" % i, im.size)

    # 预览1：8× 放大看像素颗粒（四个变体各一列）
    zoom = Image.new("RGB", (S * 8 * 4 + 24, S * 8), (30, 30, 30))
    for i, img in enumerate(tiles):
        z = Image.fromarray(img, "RGB").resize((S * 8, S * 8), Image.NEAREST)
        zoom.paste(z, (i * (S * 8 + 8), 0))
    zoom.save(os.path.join(SHOT, "_rock32_zoom.png"))

    # 预览2：1:1 实机大小铺 8×6 格（含变体轮换），看整体是否"同一种石头"
    W, H = S * 8, S * 6
    sheet = Image.new("RGB", (W, H))
    for gy in range(6):
        for gx in range(8):
            sheet.paste(Image.fromarray(tiles[(gx * 7 + gy * 13) % 4], "RGB"), (gx * S, gy * S))
    sheet.save(os.path.join(SHOT, "_rock32_tiled.png"))
    # 预览3：同上但 4× 放大，看接缝
    sheet.resize((W * 4, H * 4), Image.NEAREST).save(os.path.join(SHOT, "_rock32_tiled4x.png"))
    print("previews ok")


if __name__ == "__main__":
    main()