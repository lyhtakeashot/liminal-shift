# -*- coding: utf-8 -*-
"""重画「墙基暗龛」1x4 家具贴图（32x160，覆盖 assets/village/props/qiangji_ankan_1x4.png）。

为什么重画：原图只有最底下 64px 画了一个带边框的小暗格，上面 96px 全透明。
这个家具占地 1x4 格，敞开后上面三格露出墙皮、最底下一小块黑洞，
玩家看到的是「墙上只有一个洞」，而不是「墙基里凿出半个龛」。

新画法（画布 32x160，顶部 32px 留透明给墙带）：

  · 整个占地先按墙色铺满砖砌（和周围墙面同一套色调 + 灰缝），
    这样敞开后不会出现一条突兀的墙皮/seam；
  · 在底部 2 格挖出龛口：内侧 1px 深倒角、腔体上暗下亮（能看到砖底）；
  · 龛口里放一小包油布（《水簿》油布包）+ 石台。
  即「墙是墙，只有底下两格被凿开」。

原件备份：lab/_shots/_zz_orig_niche_backup.png
"""
import os
import sys

from PIL import Image

W, H = 32, 32 * 5          # 占地上方多 1 格（prop_rect 的约定）
PAD_TOP = 32               # 顶部这一格留给墙带，保持透明
MOUTH_H = 64               # 龛口高度：2 格
OUT = os.path.join("assets", "village", "props", "qiangji_ankan_1x4.png")

WALL = (122, 107, 90)
WALL_D = (86, 74, 58)
MORTAR = (100, 88, 73)
EDGE = (46, 40, 32)
CAV_TOP = (26, 22, 17)
CAV_BOT = (62, 52, 41)
BRICKLINE = (44, 37, 30)
SILL = (96, 83, 65)
SILL_D = (60, 51, 41)
CLOTH = (104, 84, 46)
CLOTH_HI = (134, 110, 62)
CLOTH_D = (64, 50, 30)


def px(im, x, y, c):
    if 0 <= x < W and 0 <= y < H:
        im.putpixel((x, y), c + (255,))


def main():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    y_top = PAD_TOP
    # ---- 整个占地铺墙砖（8px 一层、隔层错缝）----
    for y in range(y_top, H):
        row = (y - y_top) // 8
        for x in range(W):
            off = 0 if row % 2 == 0 else 8
            on_mortar = (y - y_top) % 8 in (0, 7) or (x + off) % 16 == 0
            px(im, x, y, MORTAR if on_mortar else WALL)

    # ---- 底部两格挖龛口 ----
    mx0, mx1 = 4, W - 5
    my0, my1 = H - MOUTH_H - 6, H - 6
    # 外沿倒角
    for y in range(my0 - 1, my1 + 1):
        px(im, mx0 - 1, y, EDGE)
        px(im, mx1 + 1, y, EDGE)
    for x in range(mx0 - 1, mx1 + 2):
        px(im, x, my0 - 1, EDGE)
    # 腔体
    span = max(1, my1 - my0)
    for y in range(my0, my1):
        t = (y - my0) / span
        t = t * t
        c = tuple(int(CAV_TOP[i] + (CAV_BOT[i] - CAV_TOP[i]) * t) for i in range(3))
        for x in range(mx0, mx1 + 1):
            px(im, x, y, c)
    for y in range(my0 + 8, my1 - 2, 9):
        for x in range(mx0, mx1 + 1):
            px(im, x, y, BRICKLINE)

    # ---- 石台 ----
    for y in range(my1, my1 + 6):
        for x in range(mx0 - 1, mx1 + 2):
            px(im, x, y, SILL if y < my1 + 4 else SILL_D)

    # ---- 油布包 ----
    bw, bh = 14, 9
    bx = (W - bw) // 2
    by = my1 - bh
    for y in range(by, my1):
        for x in range(bx, bx + bw):
            c = CLOTH
            if y == by:
                c = CLOTH_HI
            elif x in (bx, bx + bw - 1) or y == my1 - 1:
                c = CLOTH_D
            px(im, x, y, c)
    for x in (bx + 4, bx + bw - 5):
        for y in range(by, my1):
            px(im, x, y, CLOTH_D)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    im.save(OUT)

    opaque = sum(1 for x in range(W) for y in range(H) if im.getpixel((x, y))[3] > 0)
    colors = {im.getpixel((x, y)) for x in range(W) for y in range(H)}
    print("NICHE_OK path=%s size=%s colors=%d opaque=%d" % (OUT, im.size, len(colors), opaque))


if __name__ == "__main__":
    sys.exit(main())