#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""_furn2_cmp.py — 改前/改后对照拼图（before = 磁盘现有或 git HEAD，after = 预览目录）。

用法:
  python lab/_furn2_cmp.py out.png "a_1x1.png,b_2x1.png" --after lab/_shots/f2_p1
                              [--z 6] [--src head|disk]
  head: before 取 `git show HEAD:<path>`（磁盘已被覆盖时用）；
  disk: before 取当前磁盘（预览阶段用）。
"""
import io
import os
import subprocess
import sys

from PIL import Image, ImageDraw

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P2 = os.path.join(ROOT, "assets", "village", "props2")


def load_before(name, src):
    if src == "head":
        r = subprocess.run(["git", "show", "HEAD:assets/village/props2/" + name],
                           cwd=ROOT, capture_output=True)
        if r.returncode == 0:
            return Image.open(io.BytesIO(r.stdout)).convert("RGBA")
        return None
    p = os.path.join(P2, name)
    return Image.open(p).convert("RGBA") if os.path.isfile(p) else None


def main():
    args = sys.argv[1:]
    out, names = args[0], [x for x in args[1].split(",") if x]
    names = [n if n.endswith(".png") else n + ".png" for n in names]
    z = int(args[args.index("--z") + 1]) if "--z" in args else 6
    after = args[args.index("--after") + 1] if "--after" in args else None
    src = args[args.index("--src") + 1] if "--src" in args else "disk"
    rows = []
    for n in names:
        b = load_before(n, src)
        ap = os.path.join(ROOT, after, n) if after else os.path.join(P2, n)
        a = Image.open(ap).convert("RGBA") if os.path.isfile(ap) else None
        if b is None or a is None:
            print("SKIP", n)
            continue
        rows.append((n, b, a))
    if not rows:
        print("CMP_EMPTY")
        return
    pad, lab = 12, 14
    cw = max(max(b.width, a.width) * z for _, b, a in rows) + pad * 2
    ch = max(max(b.height, a.height) * z for _, b, a in rows) + pad * 2 + lab
    img = Image.new("RGBA", (cw * 2, ch * len(rows)), (26, 28, 34, 255))
    d = ImageDraw.Draw(img)
    for i, (n, b, a) in enumerate(rows):
        for j, im in enumerate((b, a)):
            big = im.resize((im.width * z, im.height * z), Image.NEAREST)
            img.alpha_composite(big, (j * cw + pad, i * ch + lab + pad))
        d.text((4, i * ch + 2), "%s   LEFT=before  RIGHT=after" % n,
               fill=(230, 236, 200, 255))
        d.rectangle([0, i * ch, cw * 2 - 1, i * ch + ch - 1],
                    outline=(60, 66, 78, 255))
    img.convert("RGB").save(out)
    print("CMP -> %s %s rows=%d" % (out, img.size, len(rows)))


if __name__ == "__main__":
    main()