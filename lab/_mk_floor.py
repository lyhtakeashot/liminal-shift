"""室内地板瓦：32×32 可平铺，1px = 1 屏幕像素，五帧各一张。

用户 m00001 要求：房屋室内地面/草皮还是草稿色块，换成正式贴图。
室内没有现成瓦（assets/village/scene/ground_aX 是室外地面），所以要生成。

五帧：
  a1_1926 / a2_1951 / a3_1976  土坯房 -> 夯土地面（暖土色 + 细碎颗粒 + 轻微斑驳）
  a4_2001                      水泥地（冷灰 + 细裂纹 + 水渍斑）
  a5_2026                      水磨石（冷灰底 + 骨料斑点）

铁律：
  * 32×32，1 贴图像素 = 1 屏幕像素，不放大重采样；
  * 每张 <= 8 色，纯色量化，无渐变无插值；
  * 首列与末列、首行与末行**逐像素相同**（和 ground_aX 的口径一致，
    实测 ground_a*_tiles*.png 四边 diff = 0），保证拼接无接缝。

画法照抄 lab/_mk_rock32.py 的整数光栅套路：
值噪声（模索引 -> 天然可平铺）-> 量化成 3 档 -> 1px 斑点。
"""

import os
import sys

import numpy as np
from PIL import Image

S = 32
DIRT = os.path.join("assets", "village", "scene")
SHOT = os.path.join("lab", "_shots")

# ---------------------------------------------------------------- 调色板
# 每个色板 <= 8 色；只写这些颜色，生成后不会出现别的颜色。
PAL = {
    # 夯土（1926/1951/1976）：暖土色，和室外 yard/dirt 同色系，但更"压平"
    "a1": [
        (150, 124, 90),    # 0 base 夯土
        (162, 136, 100),   # 1 亮一档（夯板压出来的平面）
        (176, 150, 112),   # 2 最亮（细砂砾/小石子）
        (139, 114, 82),    # 3 暗一档
        (126, 102, 72),    # 4 暗斑
        (112, 90, 62),     # 5 深颗粒
        (186, 162, 126),   # 6 亮颗粒
    ],
    # 水泥（2001）：冷灰
    "a4": [
        (152, 152, 148),   # 0 base 水泥
        (166, 166, 162),   # 1 亮面
        (180, 180, 175),   # 2 高光斑
        (140, 140, 136),   # 3 暗面
        (128, 128, 125),   # 4 砂眼
        (148, 150, 152),   # 5 水渍（偏冷偏蓝一点点）
        (134, 134, 132),   # 6 裂纹
    ],
    # 水磨石（2026）：冷灰底 + 骨料
    "a5": [
        (170, 170, 163),   # 0 base
        (184, 184, 177),   # 1 亮面
        (200, 200, 193),   # 2 白色骨料
        (154, 154, 148),   # 3 暗面
        (122, 122, 118),   # 4 黑色骨料
    ],
}


def clumps(img, rng, color, count, lo=2, hi=5):
    """随机撒 n 团小碎块（正交相连 lo..hi 个像素）。

    之前用过"值噪声 + 量化"（抄 _mk_rock32.py 的手法），32px 一平铺就
    露出网格状的斜向纹理，很难看。屋子地面是大面积重复铺的，所以这里
    改成手工点碎块：整片以底色的平色为主，只散一些 2..5px 的团块和
    1px 颗粒 —— 平铺后看不出周期。
    """
    for _ in range(int(count)):
        x = int(rng.integers(0, S))
        y = int(rng.integers(0, S))
        for _ in range(int(rng.integers(lo, hi + 1))):
            img[y, x] = color
            if rng.random() < 0.5:
                x = min(max(x + int(rng.integers(-1, 2)), 0), S - 1)
            else:
                y = min(max(y + int(rng.integers(-1, 2)), 0), S - 1)


def speckle(img, rng, color, prob, grow=0.0):
    """散布 1px 斑点；grow>0 时按概率向下长成 2px。"""
    m = rng.random((S, S)) < prob
    if grow > 0:
        g = rng.random((S, S)) < grow
        m[1:, :] |= (m[:-1, :] & g[:-1, :])
    img[m] = color


def blob(img, cx, cy, rx, ry, color):
    """整数椭圆斑（裁到画布内）。"""
    for y in range(max(0, cy - ry), min(S, cy + ry + 1)):
        for x in range(max(0, cx - rx), min(S, cx + rx + 1)):
            nx = (x - cx) / max(1e-6, rx + 0.5)
            ny = (y - cy) / max(1e-6, ry + 0.5)
            if nx * nx + ny * ny <= 1.0:
                img[y, x] = color


def crack(img, rng, color, n=2):
    """1px 细裂纹：从画布内侧某点起步的随机游走，不出画布。"""
    for _ in range(n):
        x = int(rng.integers(6, S - 7))
        y = int(rng.integers(4, S - 5))
        for _ in range(int(rng.integers(6, 10))):
            img[y, x] = color
            if rng.random() < 0.55:
                x += int(rng.integers(-1, 2))
            else:
                y += int(rng.integers(0, 2))
            x = min(max(x, 3), S - 4)
            y = min(max(y, 2), S - 3)


def weld(img):
    """首列=末列、首行=末行 -> 与 ground_aX 相同的无缝口径（四边 diff=0）。"""
    img[:, -1] = img[:, 0]
    img[-1, :] = img[0, :]


# ---------------------------------------------------------------- 五种地板
def _shift(cols, tone):
    if not tone:
        return cols
    return [tuple(min(255, max(0, v + tone)) for v in c) for c in cols]


def make_earth(seed, pal, tone=0):
    """夯土：平土色底 + 暗团块 + 细颗粒 + 少量小石子。"""
    base, l1, l2, d1, d2, sd, sl = _shift(pal, tone)
    img = np.zeros((S, S, 3), dtype=np.uint8)
    img[:] = base

    rng = np.random.default_rng(seed + 91)
    clumps(img, rng, d1, 34, 2, 5)                # 夯板压出来的暗团
    clumps(img, rng, l1, 16, 2, 4)                # 磨亮的地方
    speckle(img, rng, sd, 0.045, grow=0.18)       # 深颗粒
    speckle(img, rng, d2, 0.012)                  # 暗斑
    speckle(img, rng, sl, 0.010)                  # 亮点
    speckle(img, rng, l2, 0.006, grow=0.5)        # 小石子（偶成 2px）
    return img


def make_concrete(seed, pal):
    """水泥：很平的冷灰 + 砂眼 + 水渍 + 细裂纹。"""
    base, l1, l2, d1, d2, damp, crk = pal
    img = np.zeros((S, S, 3), dtype=np.uint8)
    img[:] = base

    rng = np.random.default_rng(seed + 91)
    clumps(img, rng, d1, 16, 2, 4)                # 抹痕（暗）
    clumps(img, rng, l1, 10, 2, 4)                 # 抹痕（亮）
    speckle(img, rng, d2, 0.038)                  # 砂眼
    speckle(img, rng, l2, 0.024)                  # 亮砂
    # 水渍：2 团，压在画布内侧，不碰接缝
    for _ in range(2):
        blob(img, int(rng.integers(10, S - 10)), int(rng.integers(9, S - 9)),
             int(rng.integers(2, 3)), int(rng.integers(1, 2)), damp)
    crack(img, rng, crk, n=1)
    return img


def make_terrazzo(seed, pal):
    """水磨石：冷灰平底 + 三档骨料（白/黑/灰），颗粒密而随机。"""
    base, l1, w, d1, dk = pal
    img = np.zeros((S, S, 3), dtype=np.uint8)
    img[:] = base

    rng = np.random.default_rng(seed + 91)
    clumps(img, rng, l1, 10, 2, 4)                 # 磨出来的亮面
    speckle(img, rng, w, 0.042, grow=0.14)        # 白骨料
    speckle(img, rng, dk, 0.042, grow=0.10)       # 黑骨料
    speckle(img, rng, d1, 0.032)                  # 灰骨料（细）
    # 撒几颗 2×2 的白石子，让颗粒有大小层次
    for _ in range(int(rng.integers(2, 5))):
        x = int(rng.integers(1, S - 2))
        y = int(rng.integers(1, S - 2))
        img[y:y + 2, x:x + 2] = w
    return img


def count_colors(img):
    return len(np.unique(img.reshape(-1, 3), axis=0))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = PAL
    specs = [
        ("floor_a1.png", make_earth(4101, p["a1"], tone=-4)),   # 1926 最旧、最暗
        ("floor_a2.png", make_earth(4202, p["a1"], tone=-1)),   # 1951
        ("floor_a3.png", make_earth(4303, p["a1"], tone=+2)),   # 1976 踩得最实
        ("floor_a4.png", make_concrete(4404, p["a4"])),         # 2001 水泥
        ("floor_a5.png", make_terrazzo(4505, p["a5"])),         # 2026 水磨石
    ]
    made = []
    bad = 0
    for name, img in specs:
        weld(img)
        ncol = count_colors(img)
        dl = int(np.abs(img[:, 0].astype(int) - img[:, -1].astype(int)).max())
        dr = int(np.abs(img[0].astype(int) - img[-1].astype(int)).max())
        flag = "OK"
        if ncol > 8 or dl > 2 or dr > 2:
            flag = "BAD"
            bad += 1
        im = Image.fromarray(img, "RGB")
        im.save(os.path.join(DIRT, name))
        made.append((name, img))
        print("%s %-14s %dx%d colours=%d edgeLR=%d edgeTB=%d" %
              (flag, name, im.size[0], im.size[1], ncol, dl, dr))
    print("FLOOR_MK_DONE bad=%d" % bad)

    # ---- 预览 ----
    os.makedirs(SHOT, exist_ok=True)
    # 1) 8× 放大，五张并排，看像素颗粒
    zoom = Image.new("RGB", (S * 8 * 5 + 32, S * 8 + 16), (24, 24, 24))
    for i, (name, img) in enumerate(made):
        z = Image.fromarray(img, "RGB").resize((S * 8, S * 8), Image.NEAREST)
        zoom.paste(z, (i * (S * 8 + 8), 8))
    zoom.save(os.path.join(SHOT, "_floor32_zoom.png"))

    # 2) 1:1 铺 6×4 格，每张一列，检查拼接缝
    sheet = Image.new("RGB", (S * 6 * 5 + 40, S * 4), (24, 24, 24))
    for i, (name, img) in enumerate(made):
        t = Image.fromarray(img, "RGB")
        for gy in range(4):
            for gx in range(6):
                sheet.paste(t, (i * (S * 6 + 10) + gx * S, gy * S))
    sheet.save(os.path.join(SHOT, "_floor32_tiled.png"))
    print("previews ok")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())