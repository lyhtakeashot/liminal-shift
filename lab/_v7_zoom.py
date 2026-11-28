# -*- coding: utf-8 -*-
"""从 v7_east_all.png 裁出一条东街院子的 6× NEAREST 特写 → lab/_shots/v7_east_zoom.png

世界是 1:1 像素绘制的（Godot 里 draw_* 直接用世界像素），把窗口开大只会看到更大范围，
不会变焦；所以「6× 特写」只能是对真实渲染结果做像素级放大，不做任何插值。
"""
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = os.path.join(ROOT, 'lab', '_shots', 'v7_east_all.png')
dst = os.path.join(ROOT, 'lab', '_shots', 'v7_east_zoom.png')
SCALE, BOX = 6, (110, 80, 640, 300)   # 两个半院子 + 院门 + 北墙

im = Image.open(src).convert('RGB')
crop = im.crop(BOX)
big = crop.resize((crop.width * SCALE, crop.height * SCALE), Image.NEAREST)
big.save(dst)
print('ZOOM %s %dx%d -> %dx%d' % (os.path.basename(dst), crop.width, crop.height,
                                 big.width, big.height))