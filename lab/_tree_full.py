"""把 3/4 视角的完整老槐（含树干、主枝）做成五档贴图。

这一版跟前面几版的根本区别：**不砍树、不做几何重塑**。
用户在 22:10 说得很清楚——他要的是「从透视角度分析」，而这个世界的相机是
3/4 俯视（y 轴同时是深度），所以树上必须有腿（树干），冠面必须挂在树干上方，
冠心自然就落在圆心的正上方；把树砍成俯视的球，反而是错的。

所以管线只做四件事，全部是「保形」的：
  1 四边 flood-fill 去白底（阈值 26，只吃纯白）；
  2 bbox 裁紧；
  3 NEAREST 缩到目标宽度（原图的块是 ~6px，平滑缩放会糊）；
  4 限色到 26 档（世界是低饱和土色，绿压一档，别跳出来）。
"""
import sys

import numpy as np
from PIL import Image

SRC = "lab/_tree_c1.png"
WIDTHS = {64: "assets/village/scene/tree_a1.png",
          128: "assets/village/scene/tree_a2.png",
          304: "assets/village/scene/tree_a3.png",
          368: "assets/village/scene/tree_a4.png",
          448: "assets/village/scene/tree_a5.png"}
BG_TOL = 26
NCOL = 26


def cut_bg(im):
    a = np.asarray(im.convert("RGB")).astype(np.int16)
    h, w, _ = a.shape
    corners = np.array([a[0, 0], a[0, w - 1], a[h - 1, 0], a[h - 1, w - 1]])
    bg = np.median(corners, axis=0)
    flat = np.abs(a - bg).max(2) <= BG_TOL
    seen = np.zeros_like(flat)
    stack = [(0, 0), (0, w - 1), (h - 1, 0), (h - 1, w - 1)]
    while stack:
        y, x = stack.pop()
        if y < 0 or x < 0 or y >= h or x >= w or seen[y, x] or not flat[y, x]:
            continue
        seen[y, x] = True
        stack += [(y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)]
    out = np.asarray(im.convert("RGBA")).copy()
    out[seen, 3] = 0
    return Image.fromarray(out, "RGBA")


def to_width(im, width):
    w, h = im.size
    th = max(1, int(round(h * width / w)))
    return im.resize((width, th), Image.NEAREST)


def quantize(im, ncol=NCOL):
    """按 alpha 掩码限色：透明像素不参与调色板统计。"""
    a = np.asarray(im)
    rgb = a[:, :, :3]
    alpha = a[:, :, 3]
    keep = alpha > 127
    q = Image.fromarray(rgb).convert("RGB").quantize(colors=ncol, method=Image.MEDIANCUT,
                                                     dither=Image.NONE)
    out = np.asarray(q.convert("RGB"))
    res = np.dstack([out, alpha]).astype(np.uint8)
    res[~keep, 3] = 0
    return Image.fromarray(res, "RGBA")


def main():
    write = "--write" in sys.argv
    src = cut_bg(Image.open(SRC))
    src = src.crop(src.getbbox())
    print("source", src.size)
    for width, path in WIDTHS.items():
        im = quantize(to_width(src, width))
        cols = len({q[:3] for q in im.getdata() if q[3] > 127})
        print(f"{width}: size={im.size} colors={cols}")
        if write:
            im.save(path)
            print("write", path)


if __name__ == "__main__":
    main()