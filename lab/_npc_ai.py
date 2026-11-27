"""AI 大图 → 1 格见方（32×32）贴图：抠白底 → 缩到 31 高 → 横向拉宽成 Q 版 → 限色 → 描边。

为什么必须「拉宽」：AI 即使被要求三头身，画出来的人也是窄肩细腰；
主角是宽脸宽身的 chunky 造型，不拉宽就成了「另一个游戏的人」。
横向系数 1.5 是拿主角比对出来的（1.35 偏瘦、1.65 开始糊）。

    python lab/_npc_ai.py w1 assets/npc_raw/w1_edit1.png [--write]
"""

import sys
import os

sys.stdout.reconfigure(encoding="utf-8")

from PIL import Image

SIZE = 32
FILL_H = 31
WIDEN = 1.5
COLORS = 16
OUTLINE = (26, 23, 20)
BG = (104, 116, 74)


def cut_white(im, tol=22):
    im = im.convert("RGBA")
    px = im.load()
    w, h = im.size
    c = [px[0, 0], px[w - 1, 0], px[0, h - 1], px[w - 1, h - 1]]
    br = sum(p[0] for p in c) / 4.0
    bg = sum(p[1] for p in c) / 4.0
    bb = sum(p[2] for p in c) / 4.0
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if abs(r - br) < tol and abs(g - bg) < tol and abs(b - bb) < tol:
                px[x, y] = (0, 0, 0, 0)
    return im


def boost(im, f=1.15):
    out = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    for y in range(SIZE):
        for x in range(SIZE):
            p = im.getpixel((x, y))
            if p[3] == 0:
                continue
            out.putpixel((x, y), tuple(min(255, max(0, int((v - 128) * f + 128))) for v in p[:3]) + (255,))
    return out


def posterize(im, n):
    rgb = im.convert("RGB").quantize(colors=n, method=Image.MEDIANCUT).convert("RGB")
    out = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    for y in range(SIZE):
        for x in range(SIZE):
            if im.getpixel((x, y))[3] > 0:
                out.putpixel((x, y), rgb.getpixel((x, y)) + (255,))
    return out


def outline(im, col=OUTLINE):
    out = im.copy()
    for y in range(SIZE):
        for x in range(SIZE):
            if im.getpixel((x, y))[3] > 0:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < SIZE and 0 <= ny < SIZE and im.getpixel((nx, ny))[3] > 0:
                    out.putpixel((x, y), col + (255,))
                    break
    return out


def convert(path, widen=WIDEN, colors=COLORS):
    src = cut_white(Image.open(path))
    body = src.crop(src.getbbox())
    W, H = body.size
    s = float(FILL_H) / H
    im = body.resize((max(1, int(round(W * s))), FILL_H), Image.NEAREST)
    if widen != 1.0:
        im = im.resize((max(1, int(round(im.width * widen))), im.height), Image.NEAREST)
    canvas = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    canvas.alpha_composite(im, ((SIZE - im.width) // 2, SIZE - im.height))
    out = outline(posterize(boost(canvas), colors))
    # 引擎约定：贴图默认朝左，facing=="right" 时才翻转（world_view._draw_npc）。
    # 参考帧是朝右的，所以统一镜像一次。
    return out.transpose(Image.FLIP_LEFT_RIGHT)


def sheet(imgs, path, scale=8):
    w = len(imgs) * (SIZE * scale + 10) + 10
    pv = Image.new("RGB", (w, SIZE * scale + 20), BG)
    for i, im in enumerate(imgs):
        t = Image.new("RGBA", (SIZE * scale, SIZE * scale), BG + (255,))
        t.alpha_composite(im.resize((SIZE * scale, SIZE * scale), Image.NEAREST))
        pv.paste(t.convert("RGB"), (10 + i * (SIZE * scale + 10), 10))
    pv.save(path)
    print("->", path)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    write = "--write" in sys.argv
    if not args:
        raise SystemExit("用法: python lab/_npc_ai.py <id> <源图> [--write]")
    rid, src = args[0], args[1]
    im = convert(src)
    sheet([im], r"lab/_shots/_ai32_%s.png" % rid)
    if write:
        os.makedirs(r"assets/npc", exist_ok=True)
        im.save(r"assets/npc/%s.png" % rid)
        print("write assets/npc/%s.png opaque=%d" % (rid, sum(1 for q in im.getdata() if q[3] > 127)))