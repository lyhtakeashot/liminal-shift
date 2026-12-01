"""程序化生成「俯视角老槐」三档贴图。

为什么不继续用 AI 图：千问出的树冠是一团圆滚滚的叶团，缩到 448 以后只剩一片
深浅斑，读起来是西兰花；而我们的世界是 32px 网格 + 2~3 阶平色 + 硬边。
程序化反而能同时拿到三件 AI 给不了的东西：
  ①**分簇**：8~11 个团块各自成团，团间留深色缝（西兰花是均匀鼓包，没有缝）；
  ②**方向光**：左上来光 ⇒ 每团左上亮、右下暗，整冠右下压一层暗；
  ③**锯齿边**：冠沿按格咬边，和 32px 网格同频。

用法：python lab/_tree_make.py [--write]
不写盘时只出对照图 lab/_shots/_tree_gen.png。
"""
import math
import os
import sys

from PIL import Image, ImageDraw

# 5 档明暗，暗→亮（橄榄绿系，压在世界的土色均值附近）
PAL = [(46, 58, 30), (58, 72, 36), (72, 88, 44), (88, 104, 52), (106, 122, 62),
       (124, 138, 74), (142, 154, 88)]
OUTLINE = (26, 23, 20)
SIZES = {304: "assets/village/scene/tree_a3.png",
         368: "assets/village/scene/tree_a4.png",
         448: "assets/village/scene/tree_a5.png"}


def rnd(seed):
    """确定性线性同余（不依赖 random 的全局状态）。"""
    s = seed & 0x7FFFFFFF

    def nxt():
        nonlocal s
        s = (s * 1103515245 + 12345) & 0x7FFFFFFF
        return s / 0x7FFFFFFF
    return nxt


def make(size, seed=7):
    S = size
    base = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(base)
    cx = cy = S * 0.5
    R = S * 0.46
    r = rnd(seed)

    # 团块：一圈大团 + 中间几个小团，半径带抖动，位置带抖动
    lobes = []
    n = 9
    for i in range(n):
        a = (i / n) * math.tau + 0.25
        rr = R * (0.52 + 0.16 * r())
        lx = cx + math.cos(a) * R * 0.55 * (0.9 + 0.2 * r())
        ly = cy + math.sin(a) * R * 0.55 * (0.9 + 0.2 * r())
        lobes.append((lx, ly, rr))
    for i in range(4):
        a = (i / 4) * math.tau + 1.1
        rr = R * (0.42 + 0.10 * r())
        lobes.append((cx + math.cos(a) * R * 0.24, cy + math.sin(a) * R * 0.24, rr))
    # 大后底：先把整体撑满，避免团块之间漏底
    d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=PAL[2])

    # 光照方向（左上）：tone 由团心相对整冠的方向决定
    for (lx, ly, rr) in lobes:
        ux = (lx - cx) / R
        uy = (ly - cy) / R
        lit = 0.5 - (ux * 0.5 + uy * 0.5)          # 左上 = 1、右下 = 0
        tone = int(round(1 + lit * 3))             # 2..5
        tone = max(1, min(len(PAL) - 1, tone))
        d.ellipse([lx - rr, ly - rr, lx + rr, ly + rr], fill=PAL[tone])
        # 团块左下角补一小块更亮的受光面，团块结构才立得起来
        hr = rr * 0.52
        hx = lx - rr * 0.22
        hy = ly - rr * 0.24
        d.ellipse([hx - hr, hy - hr, hx + hr, hy + hr], fill=PAL[min(len(PAL) - 1, tone + 1)])
        # 团块右下角压暗，团与团之间自然出现缝
        sr = rr * 0.62
        sx = lx + rr * 0.34
        sy = ly + rr * 0.36
        d.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=PAL[max(0, tone - 2)])

    # 整体右侧压暗：让冠面有体积（不然一团平绿）
    shade = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shade)
    for i in range(10):
        k = i / 9.0
        off = S * 0.10 * (k + 0.15)
        sd.ellipse([cx - R + off, cy - R + off * 0.8, cx + R + off, cy + R + off * 0.6],
                   fill=(0, 0, 0, int(9 * (1.0 - k))))
    base.alpha_composite(shade)

    # 冠沿咬边：把最外圈按 2px 方格随机抠掉一小部分，边缘不那么圆
    px = base.load()
    r2 = rnd(seed * 31 + 5)
    for y in range(S):
        for x in range(S):
            dx, dy = x - cx, y - cy
            dist = math.hypot(dx, dy)
            if dist < R * 0.94 or px[x, y][3] == 0:
                continue
            if r2() < 0.55:
                px[x, y] = (0, 0, 0, 0)

    # 1px 描边
    alpha = base.split()[3]
    out = base.copy()
    po = out.load()
    pa = alpha.load()
    for y in range(S):
        for x in range(S):
            if pa[x, y] > 127:
                continue
            near = False
            for ox, oy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + ox, y + oy
                if 0 <= nx < S and 0 <= ny < S and pa[nx, ny] > 127:
                    near = True
                    break
            if near:
                po[x, y] = OUTLINE + (255,)
    return out


def main():
    write = "--write" in sys.argv
    out = []
    for size, path in SIZES.items():
        im = make(size)
        cols = len({q[:3] for q in im.getdata() if q[3] > 127})
        print(f"{size}: colors={cols}")
        if write:
            im.save(path)
            print("write", path)
        out.append(im)
    os.makedirs("lab/_shots", exist_ok=True)
    sheet = Image.new("RGBA", (sum(i.width for i in out) + 24 * (len(out) + 1),
                               max(i.height for i in out) + 48), (40, 40, 40, 255))
    x = 24
    for im in out:
        sheet.alpha_composite(im, (x, 24))
        x += im.width + 24
    sheet.save("lab/_shots/_tree_gen.png")
    print("-> lab/_shots/_tree_gen.png")


if __name__ == "__main__":
    main()