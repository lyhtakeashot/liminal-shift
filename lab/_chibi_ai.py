"""把 AI 出的大图重新装配成 1 格见方（32×32）的 Q 版：分段缩放，不是整张压扁。

整张等比压到 32 会变成「一个穿深蓝衣服的瘦子」——因为 AI 画的是七头身。
Q 版的关键不是「小」，是「头占比大」：头单独放大、身体单独缩小再拼。

    python lab/_chibi_ai.py <输入图> [输出名]
"""

import sys
import os

sys.stdout.reconfigure(encoding="utf-8")

from PIL import Image

HEAD_RATIO = 0.32      # 原图里「头（含头巾）」占身高的比例，肉眼看图估的
HEAD_H = 13            # 拼好后头的高度（占总高 32 的 13）
BODY_H = 19            # 身体高度
OUTLINE = (24, 22, 20)


def cut_white(im, tol=18):
    # JPEG 有压缩噪点，纯白阈值抠不干净 —— 以四角均值为底色，按容差抠
    im = im.convert("RGBA")
    px = im.load()
    w, h = im.size
    corners = [px[0, 0], px[w - 1, 0], px[0, h - 1], px[w - 1, h - 1]]
    br = sum(c[0] for c in corners) / 4.0
    bg = sum(c[1] for c in corners) / 4.0
    bb = sum(c[2] for c in corners) / 4.0
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if abs(r - br) < tol and abs(g - bg) < tol and abs(b - bb) < tol:
                px[x, y] = (0, 0, 0, 0)
    return im


def fit(im, tw, th):
    w, h = im.size
    s = min(tw / w, th / h)
    return im.resize((max(1, int(w * s)), max(1, int(h * s))), Image.LANCZOS)


def compose(path, out_name):
    src = cut_white(Image.open(path).convert("RGBA"))
    bb = src.getbbox()
    body = src.crop(bb)
    W, H = body.size
    split = int(H * HEAD_RATIO)

    head = body.crop((0, 0, W, split))
    rest = body.crop((0, split, W, H))

    head = fit(head, 16, HEAD_H)
    rest = fit(rest, 20, BODY_H)

    canvas = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    canvas.alpha_composite(rest, ((32 - rest.width) // 2, 32 - rest.height))
    canvas.alpha_composite(head, ((32 - head.width) // 2, 32 - rest.height - head.height + 1))

    # 二值 alpha + 1px 描边（主角也是硬边 + 深色描边）
    px = canvas.load()
    for y in range(32):
        for x in range(32):
            r, g, b, a = px[x, y]
            px[x, y] = (r, g, b, 255) if a >= 128 else (0, 0, 0, 0)
    out = canvas.copy()
    for y in range(32):
        for x in range(32):
            if canvas.getpixel((x, y))[3]:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < 32 and 0 <= ny < 32 and canvas.getpixel((nx, ny))[3]:
                    out.putpixel((x, y), OUTLINE + (255,))
                    break

    # 预览：6 倍放大，草绿底
    bg = (104, 116, 74)
    S = 8
    tile = Image.new("RGBA", (32 * S, 32 * S), bg + (255,))
    tile.alpha_composite(out.resize((32 * S, 32 * S), Image.NEAREST))
    p = r"lab/_shots/%s.png" % out_name
    tile.convert("RGB").save(p)
    print("->", p, "bbox", bb, "opaque", sum(1 for q in out.getdata() if q[3] > 127))
    return out, p


if __name__ == "__main__":
    src = sys.argv[1]
    name = sys.argv[2] if len(sys.argv) > 2 else "_chibi_try"
    compose(src, name)