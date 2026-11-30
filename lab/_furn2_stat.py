#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""_furn2_stat.py — 逐件统计「相对 HEAD 改了多少像素」，用来写反馈报告

为什么这么量：细节通道是**幂等一次性的**（跑第二遍会按新碎面再画一轮），
所以没法「再跑一遍拿计数」。但「相对 HEAD 改了多少个像素」恰好就是本次
改动量的真实口径，而且可以随时重算：

  git show HEAD:assets/village/props2/x.png > 临时文件   # 二进制安全（cmd 重定向）
  与磁盘上的 x.png 逐像素比对 → changed / 总不透明像素

用法:
  python lab/_furn2_stat.py [--out lab/_shots/f2_stat.txt]
"""
import os
import subprocess
import sys
import tempfile

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REL = "assets/village/props2"


def head_bytes(rel_path):
    tmp = os.path.join(tempfile.gettempdir(), "_furn2_head.png")
    if os.path.exists(tmp):
        os.remove(tmp)
    # cmd 的 > 是二进制安全的；PowerShell 的 > 会写成 UTF-16 把 png 毁掉
    # 注意：git 的 ref 里必须用正斜杠（`HEAD:assets/village/...`），
    # 只有 `>` 的目标路径可以用反斜杠 —— 两者混用会拿到空文件。
    subprocess.call('cmd /c "git show HEAD:%s > %s"' % (rel_path, tmp),
                    cwd=ROOT)
    if not os.path.isfile(tmp) or os.path.getsize(tmp) == 0:
        return None
    with open(tmp, "rb") as fh:
        return fh.read()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    args = sys.argv[1:]
    out_path = args[args.index("--out") + 1] if "--out" in args else None
    d = os.path.join(ROOT, REL)
    names = sorted(f for f in os.listdir(d) if f.endswith(".png"))
    lines = []
    tot_ch = tot_px = tot_files = 0
    for n in names:
        raw = head_bytes(REL + "/" + n)
        if raw is None:
            lines.append("%-26s NEW（HEAD 里没有）" % n)
            continue
        tmp = os.path.join(tempfile.gettempdir(), "_furn2_old.png")
        with open(tmp, "wb") as fh:
            fh.write(raw)
        old = Image.open(tmp).convert("RGBA")
        new = Image.open(os.path.join(d, n)).convert("RGBA")
        if old.size != new.size:
            lines.append("%-26s SIZE %s -> %s" % (n, old.size, new.size))
            continue
        po, pn = old.load(), new.load()
        ch = sum(1 for y in range(new.height) for x in range(new.width)
                 if po[x, y] != pn[x, y])
        px = sum(1 for y in range(new.height) for x in range(new.width)
                 if pn[x, y][3] >= 128)
        pct = 100.0 * ch / px if px else 0.0
        lines.append("%-26s %3dx%-3d changed=%5d / opaque=%5d  %5.1f%%"
                     % (n, new.width, new.height, ch, px, pct))
        tot_ch += ch
        tot_px += px
        tot_files += 1
    lines.append("FURN2_STAT files=%d changed_px=%d opaque_px=%d (%.1f%%)"
                 % (tot_files, tot_ch, tot_px,
                    100.0 * tot_ch / tot_px if tot_px else 0.0))
    text = "\n".join(lines)
    print(lines[-1])
    if out_path:
        with open(os.path.join(ROOT, out_path), "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
        print("STAT_WROTE %s" % out_path)


if __name__ == "__main__":
    main()