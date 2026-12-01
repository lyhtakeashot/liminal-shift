"""AI 大树图 → 老槐三档贴图（64/128/192，1:1 上屏）后处理管线。

用法:
    python lab/_tree_ai.py lab/_tree_src_1.png [--write] [--preview]

流程（与 lab/_npc_ai.py 同一套思路，参数按「场景小件」重定）:
  1. 四边 flood-fill 抠近白底（容差 22），只保留最大的连通块（去 JPEG 噪点/残渣）
  2. 取 bbox → 等比塞进方形画布（高 0.80S、宽 ≤0.74S，底部居中）
  3. BOX 缩到 2×目标 → **分区限色**（树干/树冠两套独立调色板，绝不并色）→ NEAREST 落在目标尺寸
  4. 沿 alpha 轮廓补 1px 描边 (26,23,20)
  5. 存 RGBA，四角全透明

为什么缩放不用 LANCZOS：AI 大图边缘带 JPEG/AA 噪声，LANCZOS 会振铃出一圈灰边；
BOX（面积平均）先把噪声压平，最后一步再 NEAREST 落到整数像素 —— 硬边、无灰边，且不是「马赛克滤镜」。

    python lab/_tree_ai.py lab/_tree_src_1.png --write
"""

import sys
from collections import deque

sys.stdout.reconfigure(encoding="utf-8")

import numpy as np
from PIL import Image

OUT = {
    64: "assets/village/scene/tree_a1.png",
    128: "assets/village/scene/tree_a2.png",
    192: "assets/village/scene/tree_a3.png",
}
BG_TOL = 22
FILL_H = 0.80          # 内容高度 / 画布边长（与旧图 a3 的 154/192 对齐）
FILL_W = 0.74          # 内容宽度上限（旧图 a3 是 135/192）
N_BARK = 6             # 树干调色板
N_LEAF = 9             # 树冠调色板
OUTLINE = (26, 23, 20)
TARGET_LUM = 88        # 换色后前景平均亮度（旧图 a3 实测 63；世界瓦片均值 #6E6A58≈105）
SS = 2                 # 先按 2× 目标尺寸做，最后 NEAREST 落下


# ---------- 1. 抠底 ----------
def cut_bg(im, tol=BG_TOL):
    a = np.asarray(im.convert("RGB")).astype(np.int16)
    h, w, _ = a.shape
    corners = np.array([a[0, 0], a[0, w - 1], a[h - 1, 0], a[h - 1, w - 1]])
    bg = np.median(corners, axis=0)
    near = (np.abs(a - bg).max(axis=2) <= tol)
    # 从四边 flood-fill：只有和边连通的近白像素才是背景（树冠内部的浅色不挖洞）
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
    fg = ~seen
    # 树冠内部被围住的「天空洞」（两杈之间露白）不和边连通，上面这步留不下来 ——
    # 但它是**贴图里的一孔白**，必须一起抠掉，否则树心一块死白。
    fg &= ~near
    # 只留最大连通块
    lab = np.zeros((h, w), np.int32)
    best, bestn, cur = 0, 0, 0
    for y0 in range(h):
        for x0 in range(w):
            if not fg[y0, x0] or lab[y0, x0]:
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
                    if 0 <= ny < h and 0 <= nx < w and fg[ny, nx] and not lab[ny, nx]:
                        lab[ny, nx] = cur
                        dq.append((ny, nx))
            if n > bestn:
                best, bestn = cur, n
    fg = lab == best
    # 源图边缘还有一圈「白→绿」的抗锯齿渐变，抠底只能按容差砍掉接近纯白的那半，
    # 剩下半圈浅色会在轮廓上留一条亮边（描边补在外面反而更显眼）。
    # 源图 1024 上腐蚀 1px = 0.1% 宽度，形状无损，亮边全清。
    e = fg.copy()
    e[1:, :] &= fg[:-1, :]
    e[:-1, :] &= fg[1:, :]
    e[:, 1:] &= fg[:, :-1]
    e[:, :-1] &= fg[:, 1:]
    fg = e
    rgba = np.zeros((h, w, 4), np.uint8)
    rgba[..., :3] = a.astype(np.uint8)
    rgba[..., 3] = np.where(fg, 255, 0)
    return Image.fromarray(rgba, "RGBA")


# ---------- 2. 摆进方形画布 ----------
def place(im, size):
    body = im.crop(im.getbbox())
    bw, bh = body.size
    limit_h = int(round(size * FILL_H))
    limit_w = int(round(size * FILL_W))
    k = min(limit_h / bh, limit_w / bw)
    tw, th = max(1, int(round(bw * k))), max(1, int(round(bh * k)))
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    # 底边留在 size-2：最底下 1 行留给描边，画面上「脚线」仍在原位
    canvas.alpha_composite(body.resize((tw, th), Image.BOX), ((size - tw) // 2, size - 2 - th))
    return canvas


# ---------- 3. 分区限色 ----------
def _quant(pix, k):
    """pix: (n,3) uint8 → k 色调色板 (k,3)"""
    q = Image.fromarray(pix.reshape(-1, 1, 3), "RGB").quantize(colors=k, method=Image.MEDIANCUT)
    pal = np.array(q.getpalette()[: k * 3], np.uint8).reshape(-1, 3)
    return pal


def _nearest(pix, pal):
    d = ((pix[:, None, :].astype(np.int16) - pal[None, :, :].astype(np.int16)) ** 2).sum(2)
    return pal[d.argmin(1)]


def limit_colors(im, target_lum=TARGET_LUM):
    a = np.asarray(im).copy()
    m = a[..., 3] > 0
    raw = a[..., :3][m].astype(np.float32)
    r, g, b = raw[:, 0], raw[:, 1], raw[:, 2]
    # 树干 = 暖色（R 明显压过 G/B）；树冠 = 其余（绿/灰绿/暗部）
    bark = (r >= g + 6) & (r >= b + 10)
    # 压调（世界瓦片均值 #6E6A58，亮度约 105；树要比地面暗）
    k = float(np.clip(target_lum / max(1.0, float(raw.mean())), 0.35, 1.05))
    raw = np.clip(raw * k, 0, 255).astype(np.uint8)
    rgb = raw
    px = a[..., :3]
    if bark.sum() >= 40:
        # 两组各用各自的调色板 ⇒ 树干与树冠绝不会并成同一个颜色
        sel = px[m]                 # px[m] 是副本，必须整块写回（chained index 会丢写入）
        sel[bark] = _nearest(rgb[bark], _quant(rgb[bark], N_BARK))
        sel[~bark] = _nearest(rgb[~bark], _quant(rgb[~bark], N_LEAF))
        px[m] = sel
    else:
        px[m] = _nearest(rgb, _quant(rgb, N_LEAF))
    a[..., 3] = np.where(m, 255, 0)
    return Image.fromarray(a, "RGBA")


# ---------- 4. 描边 ----------
def outline(im, col=OUTLINE):
    a = np.asarray(im).copy()
    m = a[..., 3] > 0
    h, w = m.shape
    pad = np.zeros((h + 2, w + 2), bool)
    pad[1:-1, 1:-1] = m
    nb = (pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:])
    ring = (~m) & nb
    a[ring, 0], a[ring, 1], a[ring, 2], a[ring, 3] = col[0], col[1], col[2], 255
    return Image.fromarray(a, "RGBA")


def convert(src, size):
    im = place(cut_bg(Image.open(src)), size)
    big = limit_colors(im.resize((size * SS, size * SS), Image.BOX))
    small = big.resize((size, size), Image.NEAREST)
    return outline(small)


def sheet(pairs, path, scale=4):
    """pairs: [(旧图, 新图, 标签)] × 4 倍放大并排对照"""
    tiles = []
    for old, new, _ in pairs:
        for im in (old, new):
            s = im.width
            t = Image.new("RGBA", (s * scale, s * scale), (0, 0, 0, 0))
            t.alpha_composite(im.resize((s * scale, s * scale), Image.NEAREST))
            tiles.append(t)
    gap = 12
    W = sum(t.width for t in tiles) + gap * (len(tiles) + 1)
    H = max(t.height for t in tiles) + gap * 2
    plate = Image.new("RGB", (W, H), (110, 106, 88))
    x = gap
    for t in tiles:
        plate.paste(t, (x, gap), t)
        x += t.width + gap
    plate.save(path)
    print("->", path)


# ---------- 5. 实机截图对照（左旧右新，同一机位，4 倍）----------
#   机位由 lab/_tree_shot.gd 定死：a1 树贴图左上 (436,626) 64px；a5 左上 (372,28) 192px。
SHOT_CROPS = {
    "a1": (436, 626, 64, 18),
    "a5": (372, 28, 192, 22),
}


def cmp_shots(path="lab/_shots/tree_cmp.png", scale=4):
    rows = []
    for tag, (x, y, s, pad) in SHOT_CROPS.items():
        box = (x - pad, y - pad, x + s + pad, y + s + pad)
        pair = []
        for kind in ("old", "new"):
            im = Image.open("lab/_shots/tree_%s_%s.png" % (kind, tag)).convert("RGB")
            c = im.crop(box)
            pair.append(c.resize((c.width * scale, c.height * scale), Image.NEAREST))
        rows.append((tag, pair))
    gap, cap = 16, 18
    W = max(r[1][0].width * 2 + gap for r in rows) + gap * 2
    H = sum(r[1][0].height + cap for r in rows) + gap * (len(rows) + 1)
    from PIL import ImageDraw
    plate = Image.new("RGB", (W, H), (108, 104, 88))
    dr = ImageDraw.Draw(plate)
    y = gap
    for tag, pair in rows:
        tw = pair[0].width * 2 + gap
        x = (W - tw) // 2
        dr.text((x, y), "OLD  %s" % tag, fill=(245, 240, 225))
        dr.text((x + pair[0].width + gap, y), "NEW  %s" % tag, fill=(255, 240, 180))
        y += cap
        for i, im in enumerate(pair):
            plate.paste(im, (x + i * (pair[0].width + gap), y))
        y += pair[0].height + gap
    plate.save(path)
    print("->", path, plate.size)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    write = "--write" in sys.argv
    if "--cmp" in sys.argv:
        cmp_shots()
        raise SystemExit(0)
    if not args:
        raise SystemExit("用法: python lab/_tree_ai.py <源图> [--write]")
    src = args[0]
    olds = {s: Image.open(p).convert("RGBA") for s, p in OUT.items()}
    made = {}
    for s in (192, 128, 64):
        im = convert(src, s)
        made[s] = im
        print("%d: opaque=%d colors=%d bbox=%s" % (
            s, sum(1 for q in im.getdata() if q[3] > 127),
            len({q[:3] for q in im.getdata() if q[3] > 127}), im.getbbox()))
    sheet([(olds[s], made[s], str(s)) for s in (192, 128, 64)],
          "lab/_shots/_tree_prev.png", 4)
    if write:
        for s, p in OUT.items():
            made[s].save(p)
            print("write", p)