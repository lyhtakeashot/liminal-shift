#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""_furn2_pad_niche.py — 把孤儿件 niche_1x4.png 补成 32x160（只补透明像素）

背景：`lab/_pxaudit.py --scope props2` 的基线就有 1 个 size_bad，
`assets/village/props2/niche_1x4.png` 实测 32x128，按文件名约定 1x4 应是
32x(4*32+32)=32x160。它不在 `_ref/art/_assets_extra/props_extra.json` 里，
scripts/data/scenes/_ref 全库 grep 无任何引用（是 lab/_mk_niche.py 留下的孤儿），
所以补成约定尺寸不会有任何画面影响 —— 但四道门禁的第一道要求 bad_files=0。

补法：**在顶部补 32 行透明**（这批家具一律内容贴底、上方留空行程），
原有像素一个不动。已经 32x160 就跳过（幂等）。
"""
import sys

from PIL import Image

ROOT = r"D:\Desktop\VibeCoding\godot_project\github_game_off_shift\shift"
FP = ROOT + r"\assets\village\props2\niche_1x4.png"
WANT = (32, 160)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    im = Image.open(FP).convert("RGBA")
    if im.size == WANT:
        print("NICHE_PAD skip already=%dx%d" % im.size)
        return
    if im.size[0] != WANT[0] or im.size[1] > WANT[1]:
        print("NICHE_PAD FAIL unexpected %dx%d" % im.size)
        return 1
    out = Image.new("RGBA", WANT, (0, 0, 0, 0))
    out.alpha_composite(im, (0, WANT[1] - im.size[1]))   # 内容贴底
    out.save(FP)
    print("NICHE_PAD ok %dx%d -> %dx%d" % (im.size + WANT))
    return 0


if __name__ == "__main__":
    sys.exit(main())