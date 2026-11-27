# -*- coding: utf-8 -*-
"""NPC 贴图结构统计（N4 任务书 C3 / E8 / E9 的离线口径）。

为什么要单独一个脚本：`_npc_era.py --stat` 只给「不透明像素 / 平均饱和 / 平均明度 / 主色」，
C3 要的「颜色数」「内部色块边数」和 E8/E9 的「领口 GOLD 数」「鞋区纯黑占比」它都不打。

口径（与 _mdtest/npc_era_check.gd 对齐，别自创第二套）：
  opaque   alpha > 127 的像素数
  colors   不透明像素的**唯一 RGB** 个数（RGBA 索引，透明像素不算）
  edges    两个相邻（右/下各算一次）不透明像素 RGB 不同的条数 —— 色块轮廓每格计一条
  sat/val  只用不透明像素，HSV 的 S=(max-min)/max、V=max
  gold26   y=26..31 内 GOLD 三色的像素数（E8 要求 0）
  black58  y=58..63 内 max(r,g,b) < 40 的占比（E9 要求 <= 0.60）

用法：
  python lab/_npc_cloth_stat.py [目录] [--json]
默认目录 lab/_shots/_npc_base（改前基线副本）。
"""
import glob
import json
import os
import sys

from PIL import Image

GOLD = {(176, 134, 24), (205, 160, 76), (236, 220, 128)}
ORDER = ["w1_a1_1926", "w2_a1_1926",
         "w1_a2_1951", "w2_a2_1951", "m1_a2_1951", "m2_a2_1951",
         "w1_a3_1976", "w2_a3_1976",
         "m1_a4_2001", "m2_a4_2001",
         "w3_a5_2026", "m3_a5_2026"]


def measure(path):
    im = Image.open(path).convert("RGBA")
    W, H = im.size
    p = im.load()
    op = set()
    colors = {}
    sum_s = 0.0
    sum_v = 0.0
    gold26 = 0
    black58 = 0
    total58 = 0
    for y in range(H):
        for x in range(W):
            r, g, b, a = p[x, y]
            if a <= 127:
                continue
            op.add((x, y))
            colors[(r, g, b)] = colors.get((r, g, b), 0) + 1
            mx = max(r, g, b)
            mn = min(r, g, b)
            sum_s += 0.0 if mx == 0 else (mx - mn) / float(mx)
            sum_v += mx / 255.0
            if 26 <= y <= 31 and (r, g, b) in GOLD:
                gold26 += 1
            if 58 <= y <= 63:
                total58 += 1
                if mx < 40:
                    black58 += 1
    edges = 0
    for (x, y) in op:
        c = p[x, y][:3]
        if (x + 1, y) in op and p[x + 1, y][:3] != c:
            edges += 1
        if (x, y + 1) in op and p[x, y + 1][:3] != c:
            edges += 1
    n = max(1, len(op))
    return {
        "w": W, "h": H, "opaque": len(op), "colors": len(colors), "edges": edges,
        "sat": sum_s / n, "val": sum_v / n,
        "gold26": gold26, "black58": (black58 / float(total58)) if total58 else 0.0,
        "black58_n": black58, "total58": total58,
    }


def main():
    argv = [a for a in sys.argv[1:] if not a.startswith("--")]
    as_json = "--json" in sys.argv
    d = argv[0] if argv else "lab/_shots/_npc_base"
    out = {}
    for name in ORDER:
        path = os.path.join(d, name + ".png")
        if not os.path.exists(path):
            out[name] = None
            continue
        out[name] = measure(path)
    if as_json:
        print(json.dumps(out, indent=1, ensure_ascii=False))
        return
    print("%-12s size   opaque colors edges sat   val   gold26 black58" % "file")
    for name in ORDER:
        m = out[name]
        if m is None:
            print("%-12s MISSING" % name)
            continue
        print("%-12s %3dx%-3d opaque=%4d colors=%3d edges=%4d sat=%.3f val=%.3f "
              "gold26=%d black58=%.2f(%d/%d)" % (
                  name, m["w"], m["h"], m["opaque"], m["colors"], m["edges"],
                  m["sat"], m["val"], m["gold26"], m["black58"],
                  m["black58_n"], m["total58"]))


if __name__ == "__main__":
    main()