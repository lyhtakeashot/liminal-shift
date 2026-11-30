#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""_furn2_sheet.py — furn-art2 检查用拼图（只读 png，不改任何资产）

用法:
  python lab/_furn2_sheet.py zoom  out.png  kezhuo_2x1.png,paodao_1x1.png  [--z 6]
  python lab/_furn2_sheet.py beforeafter out.png name1,name2  [--z 6]
      before 取自 git HEAD（GBK 无关：用 git show 写入临时 buffer）

输出：每格 = 若干倍最近邻放大 + 文件名标签，深色底。
"""
import os
import subprocess
import sys

from PIL import Image, ImageDraw

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P2 = os.path.join(ROOT, "assets", "village", "props2")
SRC = [P2]          # load_cur 的读取目录，--dir 可改（预览目录）


def load_cur(name):
    p = name if os.path.isabs(name) else os.path.join(SRC[0], name)
    return Image.open(p).convert("RGBA") if os.path.isfile(p) else None


def load_head(name):
    rel = "assets/village/props2/" + name
    try:
        out = subprocess.run(["git", "show", "HEAD:" + rel], cwd=ROOT,
                             capture_output=True)
        if out.returncode != 0:
            return None
        import io
        return Image.open(io.BytesIO(out.stdout)).convert("RGBA")
    except Exception:
        return None


def sheet(rows, out, zoom=6, bg=(26, 28, 34, 255)):
    """rows = [(label, im), ...] 每行一张，竖排。"""
    items = [(lab, im) for lab, im in rows if im is not None]
    if not items:
        print("SHEET_EMPTY")
        return
    pad = 12
    lab_h = 14
    cw = max(im.width * zoom for _, im in items) + pad * 2
    chh = max(im.height * zoom for _, im in items) + pad * 2 + lab_h
    img = Image.new("RGBA", (cw, chh * len(items)), bg)
    d = ImageDraw.Draw(img)
    for i, (lab, im) in enumerate(items):
        big = im.resize((im.width * zoom, im.height * zoom), Image.NEAREST)
        oy = i * chh + lab_h + pad
        img.alpha_composite(big, ((cw - big.width) // 2, oy))
        d.text((4, i * chh + 2), "%s  (%dx%d @%dx)" % (lab, im.width, im.height, zoom),
               fill=(230, 236, 200, 255))
        d.rectangle([0, i * chh, cw - 1, i * chh + chh - 1], outline=(60, 66, 78, 255))
    img.convert("RGB").save(out)
    print("SHEET ->", out, img.size)


def grid(names, out, zoom=6, cols=4, bg=(26, 28, 34, 255)):
    """name 列表排成网格（按原尺寸放大，不裁剪）。"""
    items = []
    for n in names:
        im = load_cur(n)
        if im is not None:
            items.append((n, im))
    if not items:
        print("SHEET_EMPTY")
        return
    pad, lab_h = 10, 14
    cw = max(im.width * zoom for _, im in items) + pad * 2
    chh = max(im.height * zoom for _, im in items) + pad * 2 + lab_h
    rows = (len(items) + cols - 1) // cols
    img = Image.new("RGBA", (cw * cols, chh * rows), bg)
    d = ImageDraw.Draw(img)
    for i, (n, im) in enumerate(items):
        big = im.resize((im.width * zoom, im.height * zoom), Image.NEAREST)
        ox = (i % cols) * cw
        oy = (i // cols) * chh
        img.alpha_composite(big, (ox + (cw - big.width) // 2, oy + lab_h + pad))
        d.text((ox + 4, oy + 2), n, fill=(230, 236, 200, 255))
        d.rectangle([ox, oy, ox + cw - 1, oy + chh - 1], outline=(60, 66, 78, 255))
    img.convert("RGB").save(out)
    print("GRID ->", out, img.size)


def main():
    args = sys.argv[1:]
    cmd = args[0]
    out = args[1]
    names = [x for x in args[2].split(",") if x]
    names = [n if n.endswith(".png") else n + ".png" for n in names]
    zoom = 6
    if "--z" in args:
        zoom = int(args[args.index("--z") + 1])
    if "--dir" in args:                      # 读预览目录而不是磁盘资产
        SRC[0] = os.path.join(ROOT, args[args.index("--dir") + 1])
    cols = int(args[args.index("--cols") + 1]) if "--cols" in args else 4
    if cmd == "zoom":
        sheet([(n, load_cur(n)) for n in names], out, zoom)
    elif cmd == "grid":
        grid(names, out, zoom, cols)
    elif cmd == "beforeafter":
        rows = []
        for n in names:
            rows.append(("BEFORE " + n, load_head(n)))
            rows.append(("AFTER  " + n, load_cur(n)))
        sheet(rows, out, zoom)
    else:
        print("usage: zoom|grid|beforeafter out.png name1,name2 [--z 6]")


if __name__ == "__main__":
    main()