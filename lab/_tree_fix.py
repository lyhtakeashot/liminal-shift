"""把千问出的树冠重做成「像树」的像素图（不再压成西兰花）。

上一版管线的问题：BOX 平滑缩放 + 9 档分量限色 ⇒ 叶团之间所有细节被抹平，
只剩一片深浅斑。这一版改三件事：
  1. **NEAREST 采样**：原图本身是像素块风（块约 16px），平滑缩放反而糊掉块感；
  2. **保留 16 档明暗**：只做「按亮度分段」不许并色，团块边界留得住；
  3. **方向光**：左上提亮、右下压暗（+ 冠右下 1 圈暗边），冠面才有球感；
     西兰花之所以像西兰花，就是因为它没有方向光、处处一样亮。
"""
import math
import sys

import numpy as np
from PIL import Image

SRC = "lab/_tree_top_1.png"
SIZES = {64: "assets/village/scene/tree_a1.png",
         128: "assets/village/scene/tree_a2.png",
         304: "assets/village/scene/tree_a3.png",
         368: "assets/village/scene/tree_a4.png",
         448: "assets/village/scene/tree_a5.png"}
BG_TOL = 22
OUTLINE = (26, 23, 20)
# 16 档橄榄绿：暗→亮。故意留很窄的步长，才不会出现大块平色。
PAL = [(34, 42, 24), (40, 49, 27), (46, 56, 30), (52, 63, 33), (58, 70, 36),
       (64, 77, 39), (70, 84, 42), (78, 92, 46), (86, 100, 50), (94, 108, 54),
       (102, 116, 58), (110, 124, 62), (120, 133, 68), (132, 143, 76),
       (146, 155, 86), (162, 170, 98)]


def cut_bg(im, tol=BG_TOL):
    a = np.asarray(im.convert("RGB")).astype(np.int16)
    h, w, _ = a.shape
    corners = np.array([a[0, 0], a[0, w - 1], a[h - 1, 0], a[h - 1, w - 1]])
    bg = np.median(corners, axis=0)
    d = np.abs(a - bg).max(2)
    mask = d <= tol
    seen = np.zeros_like(mask)
    stack = [(0, 0), (0, w - 1), (h - 1, 0), (h - 1, w - 1)]
    while stack:
        y, x = stack.pop()
        if y < 0 or x < 0 or y >= h or x >= w or seen[y, x] or not mask[y, x]:
            continue
        seen[y, x] = True
        stack += [(y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)]
    out = np.asarray(im.convert("RGBA")).copy()
    out[seen, 3] = 0
    return Image.fromarray(out, "RGBA")


def biggest_blob(im):
    a = np.asarray(im)
    h, w = a.shape[:2]
    seen = np.zeros((h, w), bool)
    best, bestn = None, 0
    for y0 in range(0, h, 4):
        for x0 in range(0, w, 4):
            if seen[y0, x0] or a[y0, x0, 3] < 128:
                continue
            q = [(y0, x0)]
            seen[y0, x0] = True
            cells = []
            while q:
                y, x = q.pop()
                cells.append((y, x))
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    ny, nx = y + dy, x + dx
                    if 0 <= ny < h and 0 <= nx < w and not seen[ny, nx] and a[ny, nx, 3] > 128:
                        seen[ny, nx] = True
                        q.append((ny, nx))
            if len(cells) > bestn:
                bestn, best = len(cells), cells
    out = np.zeros_like(a)
    for y, x in best:
        out[y, x] = a[y, x]
    return Image.fromarray(out, "RGBA")


def shade_and_palette(im):
    a = np.asarray(im).astype(np.float32)
    h, w = a.shape[:2]
    rgb, al = a[:, :, :3], a[:, :, 3]
    keep = al > 127
    lum = (0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]) / 255.0
    # 方向光：左上来光。u 为相对冠心的归一化坐标（左上 = -,-）
    yy, xx = np.mgrid[0:h, 0:w]
    cx, cy = w * 0.5, h * 0.5
    u = (xx - cx) / (w * 0.5)
    v = (yy - cy) / (h * 0.5)
    lit = 0.5 - 0.42 * (u * 0.5 + v * 0.5)      # 左上 ≈ 0.71、右下 ≈ 0.29
    lit = np.clip(lit, 0.12, 0.92)
    # 冠右下压一圈暗（体积感的另一半）
    rad = np.sqrt(u * u + v * v)
    rim = np.clip((rad - 0.55) / 0.45, 0.0, 1.0) * np.clip(-(u + v) * 0.5 + 0.55, 0.0, 1.0)
    lum2 = np.clip(lum * (0.62 + 0.62 * lit) * (1.0 - 0.30 * rim), 0.0, 1.0)
    lo, hi = float(lum2[keep].min()), float(lum2[keep].max())
    hi = max(hi, lo + 1e-3)
    t = np.clip((lum2 - lo) / (hi - lo), 0.0, 1.0)
    pal = np.array(PAL, np.float32)
    idx = np.clip((t * (len(pal) - 1)).round().astype(int), 0, len(pal) - 1)
    out = pal[idx]
    out[~keep] = 0.0
    return Image.fromarray(np.dstack([out, al]).astype(np.uint8), "RGBA")


def outline(im, col=OUTLINE):
    a = np.asarray(im).copy()
    al = a[:, :, 3] > 127
    h, w = al.shape
    edge = np.zeros_like(al)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        edge |= (~np.roll(np.roll(al, dy, 0), dx, 1))
    edge &= al
    a[edge, 0], a[edge, 1], a[edge, 2] = col
    return Image.fromarray(a, "RGBA")


def drop_trunk(im):
    """从下往上削掉露出来的树干残根。

    用户口径：这个视角看不到根部，「显现出来的贴图应该舍弃根部」。
    做法：冠面宽度先算出来，从最底行往上走，只要整行可见宽度 < 冠宽 62%，
    就当它是那一小截树桩削掉；同一条竖带上的两翼再各收 1px，边缘才不会留台阶。
    """
    a = np.asarray(im).copy()
    h, w = a.shape[:2]
    al = a[:, :, 3] > 127
    widths = al.sum(1)
    full = int(widths.max())
    cut = h
    for y in range(h - 1, -1, -1):
        if widths[y] >= full * 0.80:
            cut = y + 1
            break
    if 0 < cut < h:
        a[cut:, :, 3] = 0
        # 削完之后把这一带两翼的孤立像素抹掉，避免留个「平底台阶」
        al2 = a[:, :, 3] > 127
        for y in range(max(0, cut - 6), cut):
            row = np.where(al2[y])[0]
            if row.size and (row.min() < w * 0.2 or row.max() > w * 0.8):
                a[y, :, 3] = 0
    return Image.fromarray(a, "RGBA")


def round_bottom(im):
    """把削完树桩的「平底」改成椭圆的弧底。

    直接横切一刀会留下一条直线底边，俯视角下像被裁掉一块。这里按冠的
    外接椭圆把底缘收成弧线（只删像素、不补像素），上下曲率才对得上。
    """
    a = np.asarray(im).copy()
    h, w = a.shape[:2]
    al = a[:, :, 3] > 127
    ys, xs = np.where(al)
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    rx, ry = (x1 - x0) / 2.0, (y1 - y0) / 2.0
    yy, xx = np.mgrid[0:h, 0:w]
    inside = (((xx - cx) / (rx * 1.03)) ** 2 + ((yy - cy) / (ry * 1.03)) ** 2) <= 1.0
    a[al & ~inside, 3] = 0
    return Image.fromarray(a, "RGBA")


def add_crevices(im, n=7):
    """在平面化的树冠上加几条叶隙（从冠沿往冠心走的暗折缝）。

    纯圆的冠面读起来是「绿球」，真实树冠是一簇簇叶团，团与团之间是暗缝。
    这些缝只压暗 2 档色、宽度 2~3px，够读成结构又不至于变成裂纹。
    """
    a = np.asarray(im).astype(np.int16)
    h, w = a.shape[:2]
    al = a[:, :, 3] > 127
    ys, xs = np.where(al)
    cy, cx = (ys.min() + ys.max()) / 2.0, (xs.min() + xs.max()) / 2.0
    R = min((ys.max() - ys.min()), (xs.max() - xs.min())) / 2.0
    thick = max(2, int(round(h / 150.0)))
    for k in range(n):
        ang = (k / n) * 2 * math.pi + 0.42
        steps = int(R * 1.0)
        for t in range(int(R * 0.42), steps):
            rr = t
            wob = math.sin(t * 0.045 + k * 1.7) * (R * 0.045)
            aa = ang + wob / max(rr, 1.0)
            px = int(round(cx + math.cos(aa) * rr))
            py = int(round(cy + math.sin(aa) * rr))
            for dy in range(-thick // 2, thick // 2 + 1):
                for dx in range(-thick // 2, thick // 2 + 1):
                    x, y = px + dx, py + dy
                    if 0 <= x < w and 0 <= y < h and al[y, x]:
                        # 只在亮的叶面上压暗，深色区域保持不动，缝才不会糊成一片黑
                        if int(a[y, x, 1]) > PAL[4][1] - 4:
                            a[y, x, :3] = np.clip(a[y, x, :3] * 0.80, 0, 255)
    a[:, :, 3] = np.where(al, 255, 0)
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def convert(src, size):
    im = Image.open(src)
    im = biggest_blob(cut_bg(im))
    im = drop_trunk(im)
    im = round_bottom(im)
    im = im.crop(im.getbbox())
    w, h = im.size
    tw = int(round(size * 0.94))
    th = max(1, int(round(h * tw / w)))
    im = im.resize((tw, th), Image.NEAREST)
    im = shade_and_palette(im)
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    canvas.alpha_composite(im, ((size - tw) // 2, (size - th) // 2))
    return outline(canvas)


def main():
    write = "--write" in sys.argv
    made = []
    for size, path in SIZES.items():
        im = convert(SRC, size)
        cols = len({q[:3] for q in im.getdata() if q[3] > 127})
        print(f"{size}: colors={cols}")
        made.append(im)
        if write:
            im.save(path)
            print("write", path)
    # 对照图：三档并排（深灰底），无论写不写盘都出，方便目视
    pad = 24
    sheet = Image.new("RGBA", (sum(i.width for i in made) + pad * (len(made) + 1),
                               max(i.height for i in made) + pad * 2), (40, 40, 40, 255))
    x = pad
    for im in made:
        sheet.alpha_composite(im, (x, pad))
        x += im.width + pad
    sheet.save("lab/_shots/_tree_fix.png")
    print("-> lab/_shots/_tree_fix.png")


if __name__ == "__main__":
    main()