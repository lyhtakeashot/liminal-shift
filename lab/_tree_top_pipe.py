"""俯视角老槐：AI 大图 → 三档贴图（224/256/288），俯视冠 + 短树干，不画根。

为什么重画：用户指出「树在环岛中心、镜头是俯视，应该看到树顶而不是连根拔起」——
正侧视的树放在俯视地图上就是一张立牌。这张图是从上往下看：冠面占满、树干只露一截。

用法:
    python lab/_tree_top_pipe.py lab/_tree_top_1.png [--write]

管线（与 lab/_tree_ai.py 同一套思路，参数按「俯视」重定）:
  1. 四边 flood-fill 抠近白底（容差 22），只保留最大连通块
  2. 取 bbox → BOX 等比缩到画布宽 0.94（俯视要占满）→ 底部居中
  3. 分区限色：树冠（绿系 9 档）/ 树干（棕系 6 档），按亮度插值，绝不并色
  4. 沿 alpha 轮廓补 1px 描边 (26,23,20)
  5. 压到世界均值亮度（和瓦片同一套土色系）
"""

import os
import sys
from collections import deque

sys.stdout.reconfigure(encoding="utf-8")

import numpy as np
from PIL import Image

SIZES = {304: "assets/village/scene/tree_a3.png",
         368: "assets/village/scene/tree_a4.png",
         448: "assets/village/scene/tree_a5.png"}
BG_TOL = 22
FILL_W = 0.94
OUTLINE = (26, 23, 20)

# 树冠：暗→亮（9 档，橄榄绿，饱和度压低，配合世界土色系）
LEAF = [(38, 44, 26), (52, 60, 32), (66, 76, 38), (82, 92, 44),
        (98, 108, 50), (116, 124, 58), (134, 140, 68), (152, 156, 80),
        (170, 172, 96)]
# 树干：暗→亮（6 档，冷棕）
BARK = [(44, 34, 26), (60, 46, 34), (78, 60, 44), (98, 76, 54),
        (118, 94, 68), (140, 114, 84)]


def cut_bg(im, tol=BG_TOL):
    a = np.asarray(im.convert("RGB")).astype(np.int16)
    h, w, _ = a.shape
    corners = np.array([a[0, 0], a[0, w - 1], a[h - 1, 0], a[h - 1, w - 1]])
    bg = np.median(corners, axis=0)
    near = (np.abs(a - bg).max(axis=2) <= tol)
    seen = np.zeros((h, w), bool)
    dq = deque()
    for x in range(w):
        for y in (0, h - 1):
            if near[y, x] and not seen[y, x]:
                seen[y, x] = True
                dq.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if near[y, x] and not seen[y, x]:
                seen[y, x] = True
                dq.append((y, x))
    while dq:
        y, x = dq.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and near[ny, nx] and not seen[ny, nx]:
                seen[ny, nx] = True
                dq.append((ny, nx))
    alpha = np.where(seen, 0, 255).astype(np.uint8)
    out = np.dstack([np.asarray(im.convert("RGB")), alpha])
    return Image.fromarray(out, "RGBA")


def biggest_blob(im):
    a = np.asarray(im)
    mask = a[:, :, 3] > 127
    h, w = mask.shape
    lab = np.zeros((h, w), np.int32)
    best, best_n, cur = 0, 0, 0
    for y0 in range(h):
        for x0 in range(w):
            if not mask[y0, x0] or lab[y0, x0]:
                continue
            cur += 1
            n = 0
            dq = deque([(y0, x0)])
            lab[y0, x0] = cur
            while dq:
                y, x = dq.popleft()
                n += 1
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    ny, nx = y + dy, x + dx
                    if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not lab[ny, nx]:
                        lab[ny, nx] = cur
                        dq.append((ny, nx))
            if n > best_n:
                best, best_n = cur, n
    keep = mask if best == 0 else (lab == best)
    out = a.copy()
    out[~keep, 3] = 0
    return Image.fromarray(out, "RGBA")


def quantize(im):
    a = np.asarray(im).astype(np.float32)
    rgb, al = a[:, :, :3], a[:, :, 3]
    keep = al > 127
    # 棕色判据：暖、偏暗、r>g>b（在整图上算，掩码形状才和图像一致）
    warm = (rgb[:, :, 0] > rgb[:, :, 1] + 8) & (rgb[:, :, 1] >= rgb[:, :, 2]) \
        & (rgb[:, :, 0] > 55)
    lum = (0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]) / 255.0
    lo = float(lum[keep].min()) if keep.any() else 0.0
    hi = float(lum[keep].max()) if keep.any() else 1.0
    hi = max(hi, lo + 1e-3)
    out = np.zeros_like(rgb)
    for sel_bark in (False, True):
        pal = np.array(BARK if sel_bark else LEAF, np.float32)
        use = keep & (warm if sel_bark else ~warm)
        if not use.any():
            continue
        t = np.clip((lum[use] - lo) / (hi - lo), 0.0, 1.0)
        idx = np.clip((t * (len(pal) - 1)).round().astype(int), 0, len(pal) - 1)
        out[use] = pal[idx]
    res = np.dstack([out, al]).astype(np.uint8)
    return Image.fromarray(res, "RGBA")


def outline(im, col=OUTLINE):
    a = np.asarray(im).copy()
    al = a[:, :, 3] > 127
    h, w = al.shape
    edge = np.zeros_like(al)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        sh = np.roll(np.roll(al, dy, 0), dx, 1)
        edge |= (~sh)
    edge &= al
    a[edge, 0], a[edge, 1], a[edge, 2] = col
    return Image.fromarray(a, "RGBA")


def drop_trunk(im):
    """去掉树底下那截树干。

    俯视角下树干在树冠底下、根本看不见；留在图里会变成一根悬空的短棍，
    还把整个树冠往上顶（贴图按底边对齐圆的底边），于是「根不在环岛中心」。
    做法：自下而上一行行看宽度，一旦窄于冠宽的 55% 就判为树干，整行切掉。
    """
    a = np.asarray(im)
    al = a[:, :, 3] > 127
    rows = np.where(al.any(1))[0]
    if not len(rows):
        return im
    w = al.sum(1)
    wmax = int(w[rows].max())
    keep = rows[-1]
    for y in range(int(rows[-1]), int(rows[0]) - 1, -1):
        if w[y] >= wmax * 0.55:
            keep = y
            break
    return im.crop((0, 0, im.size[0], keep + 1))


def erase_trunk_base(im):
    """树冠底部正中那点棕色是树干露出来的根颈，一并抹掉。

    俯视角看不见树干，留着就是一小块「悬空的木桩」。抹法：这些像素向上找第一个
    非棕色的不透明像素，复制它的颜色 —— 比填纯色自然，不会留一块死斑。
    """
    a = np.asarray(im).astype(np.uint8).copy()
    h, w = a.shape[0], a.shape[1]
    rgb, al = a[:, :, :3].astype(np.int16), a[:, :, 3]
    warm = ((rgb[:, :, 0] > rgb[:, :, 1] + 8) & (rgb[:, :, 1] >= rgb[:, :, 2])
            & (rgb[:, :, 0] > 55) & (al > 127))
    y0 = int(h * 0.72)
    x0, x1 = int(w * 0.50 - w * 0.20), int(w * 0.50 + w * 0.20)
    sub = warm[y0:, x0:x1]
    ys, xs = np.where(sub)
    for y, x in zip(ys, xs):
        yy, xx = y + y0, x + x0
        src = None
        for up in range(1, 24):
            ty = yy - up
            if ty < 0:
                break
            if al[ty, xx] > 127 and not warm[ty, xx]:
                src = ty
                break
        if src is not None:
            a[yy, xx, :3] = a[src, xx, :3]
    return Image.fromarray(a, "RGBA")


def convert(src, size):
    im = Image.open(src)
    im = biggest_blob(cut_bg(im))
    bb = im.getbbox()
    im = im.crop(bb)
    im = erase_trunk_base(drop_trunk(im))
    im = im.crop(im.getbbox())
    w, h = im.size
    tw = int(round(size * FILL_W))
    th = max(1, int(round(h * tw / w)))
    im = im.resize((tw, th), Image.BOX)
    im = quantize(im)
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    x = (size - tw) // 2
    # **居中**而不是贴底：贴图版按底边对齐圆的底边（world_view._prop_box），
    # 冠面居中后冠心才正好落在环岛圆心。
    y = (size - th) // 2
    canvas.alpha_composite(im, (max(0, x), max(0, y)))
    canvas = outline(canvas)
    return canvas


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    write = "--write" in sys.argv
    if not args:
        raise SystemExit("用法: python lab/_tree_top_pipe.py <源图> [--write]")
    src = args[0]
    made = {}
    for size, path in SIZES.items():
        im = convert(src, size)
        made[size] = im
        bb = im.getbbox()
        print("%d: bbox=%s vis=%dx%d colors=%d" % (
            size, bb, bb[2] - bb[0], bb[3] - bb[1],
            len({q[:3] for q in im.getdata() if q[3] > 127})))
        if write:
            im.save(path)
            print("write", path)
    # 对比图：三档并排 + 世界底色
    gap, pad = 8, 12
    W = sum(m.width for m in made.values()) + gap * 2 + pad * 2
    H = max(m.height for m in made.values()) + pad * 2
    plate = Image.new("RGB", (W, H), (110, 106, 88))
    x = pad
    for m in made.values():
        plate.paste(m, (x, pad), m)
        x += m.width + gap
    plate.save("lab/_shots/_tree_top_prev.png")
    print("-> lab/_shots/_tree_top_prev.png", plate.size)