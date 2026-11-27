"""把 32×32 精灵「像素化」得更像手工像素画：去噪 + 限色 + 统一描边。

「AI 画的像素画」看着不像像素画，主要不是比例问题，是**每个像素都在随机抖色**：
头发里混着七八个相近的棕色、衣服阴影里有杂色单像素。手绘像素画是每一块一个平色，
明暗阶是断开的。这个脚本做三件事：

  1. despeckle  把「邻域里没有同色」的孤立像素改成邻域主色（1px 噪点清掉）
  2. 限色       把颜色合并到 N 色（按明度/色相聚类，保留主色）
  3. 描边统一   沿 alpha 轮廓补一圈固定深色

    python lab/_clean32.py <源图> <输出> [--scale 12]
"""

import sys
from collections import Counter

sys.stdout.reconfigure(encoding="utf-8")

from PIL import Image

BG = (104, 116, 74)


def despeckle(im, passes=1):
    w, h = im.size
    px = im.load()
    for _ in range(passes):
        snap = [[px[x, y] for x in range(w)] for y in range(h)]
        for y in range(h):
            for x in range(w):
                p = snap[y][x]
                if p[3] < 128:
                    continue
                nb = []
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < w and 0 <= ny < h and snap[ny][nx][3] >= 128:
                        nb.append(snap[ny][nx][:3])
                if not nb:
                    continue
                if p[:3] not in nb:
                    nb.append(p[:3])
                    c = Counter(nb).most_common(1)[0]
                    if c[1] >= 2:
                        px[x, y] = c[0] + (255,)
    return im


def limit(im, n=14):
    """按出现频次保留前 n 个颜色，其余映射到最近的保留色。"""
    px = im.load()
    w, h = im.size
    cnt = Counter()
    for y in range(h):
        for x in range(w):
            p = px[x, y]
            if p[3] >= 128:
                cnt[p[:3]] += 1
    keep = [c for c, _ in cnt.most_common(n)]

    def near(c):
        return min(keep, key=lambda k: (k[0] - c[0]) ** 2 + (k[1] - c[1]) ** 2 + (k[2] - c[2]) ** 2)

    cache = {}
    for y in range(h):
        for x in range(w):
            p = px[x, y]
            if p[3] < 128:
                continue
            c = p[:3]
            if c in cache:
                px[x, y] = cache[c] + (255,)
                continue
            q = near(c)
            cache[c] = q
            px[x, y] = q + (255,)
    return im


def outline(im, col=(30, 26, 22)):
    w, h = im.size
    out = im.copy()
    px = out.load()
    src = im.load()
    for y in range(h):
        for x in range(w):
            if src[x, y][3] >= 128:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and src[nx, ny][3] >= 128:
                    px[x, y] = col + (255,)
                    break
    return out


def preview(tiles, path, scale=12):
    w = len(tiles) * (32 * scale + 8) + 8
    img = Image.new("RGB", (w, 32 * scale + 16), BG)
    for i, t in enumerate(tiles):
        big = Image.alpha_composite(
            Image.new("RGBA", (32 * scale, 32 * scale), BG + (255,)),
            t.resize((32 * scale, 32 * scale), Image.NEAREST),
        )
        img.paste(big.convert("RGB"), (8 + i * (32 * scale + 8), 8))
    img.save(path)
    print("->", path)


if __name__ == "__main__":
    src = sys.argv[1]
    out = sys.argv[2]
    scale = 12
    if "--scale" in sys.argv:
        scale = int(sys.argv[sys.argv.index("--scale") + 1])

    im = Image.open(src).convert("RGBA")
    tiles = []
    n = im.size[0] // im.size[1] if im.size[1] == 32 else 1
    if im.size == (32, 32):
        tiles = [im]
    else:
        tiles = [im.crop((i * 32, 0, i * 32 + 32, 32)) for i in range(n)]

    cleaned = []
    for t in tiles:
        c = despeckle(t.copy(), 2)
        c = limit(c, 14)
        c = outline(c)
        cleaned.append(c)

    preview(tiles[:4] + cleaned[:4], out, scale)
    print("tiles=%d" % len(tiles))