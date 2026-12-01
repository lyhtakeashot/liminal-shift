"""手绘式像素老槐（俯视 3/4 视角），五档同构。

上一版错在两处，用户都点出来了：
  ① 我把「根」砍了 —— 但伪 2D（星露谷那种）世界里，树干是**最关键的识别线索**
     （相机不是正俯视，是 3/4：y 轴同时是深度 ⇒ 树冠在右上、树干在左下露出来）；
  ② 冠面是一个椭圆 —— 椭圆的剪影叫「球」，不叫「树」。

这一版按真正的 3/4 树画：
  · 树干 + 两条主枝 + 板根，都在画面上露出来；
  · 冠面是**分簇**的：10 个外簇 + 4 个内簇，每簇自带亮面/暗面，簇与簇之间留深缝；
  · 剪影用「分瓣半径」而不是椭圆：r(θ) = R·(1 + 0.11·sin5θ + 0.05·sin9θ)，
    再按 4px 网格落块（先在 1/4 分辨率画再 NEAREST 放大），块感才和 32px 世界同频；
  · 冠下压出 3 处「漏光洞」，透出后面的地面/枝干，球是没有洞的。

用法：python lab/_tree_draw.py [--write]
"""
import math
import random
import sys

from PIL import Image, ImageDraw

# 16 档里挑 5 档做冠，另 3 档做树干；世界是低饱和土色，绿要压暗一档
LEAF = [(46, 58, 32), (58, 72, 40), (74, 90, 50), (92, 108, 62), (112, 126, 76)]
BARK = [(48, 38, 28), (66, 52, 38), (86, 68, 50)]
OUTLINE = (26, 23, 20)

SIZES = {64: "assets/village/scene/tree_a1.png",
         128: "assets/village/scene/tree_a2.png",
         256: "assets/village/scene/tree_a3.png",
         352: "assets/village/scene/tree_a4.png",
         448: "assets/village/scene/tree_a5.png"}


def _lobed_mask(S, cx, cy, R, rnd):
    """分瓣半径：给冠面一个「一簇一簇」的剪影，而不是圆。"""
    phase = rnd.uniform(0, math.tau)
    mask = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(mask)
    pts = []
    for i in range(180):
        t = i / 180.0 * math.tau
        r = R * (1.0 + 0.11 * math.sin(5 * t + phase) + 0.05 * math.sin(9 * t + phase * 2))
        pts.append((cx + math.cos(t) * r, cy + math.sin(t) * r * 0.92))
    d.polygon(pts, fill=255)
    return mask


def draw_tree(size, seed=11):
    # 先在 1/4 分辨率上画，再 NEAREST 放大 —— 每个「像素」就是 4px 块
    k = size / 448.0
    S = max(16, int(round(size / 4.0)))
    rnd = random.Random(seed)
    sc = S / 112.0                      # 以 112 为设计基准

    def P(x, y):
        return (x * sc, y * sc)

    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    # ---------- 树干 + 板根 ----------
    trunk_w = max(2, int(3.2 * sc))
    tx = 56 * sc
    d.rectangle([tx - trunk_w, 66 * sc, tx + trunk_w, 100 * sc], fill=BARK[1])
    d.rectangle([tx - trunk_w, 66 * sc, tx - 0.2 * sc, 100 * sc], fill=BARK[2])   # 左侧受光
    # 板根
    d.polygon([P(53, 100), P(59, 100), P(64, 107), P(48, 107)], fill=BARK[0])
    d.polygon([P(53.4, 100), P(56, 100), P(56, 106), P(51.4, 106)], fill=BARK[1])

    # ---------- 主枝（从树干斜插进冠里）----------
    for (x0, y0, x1, y1) in ((56, 74, 40, 54), (56, 72, 72, 52), (56, 78, 47, 62)):
        d.line([P(x0, y0), P(x1, y1)], fill=BARK[0], width=max(1, int(1.6 * sc)))

    # ---------- 冠：外簇 10 个 + 内簇 4 个 ----------
    cx, cy = 56 * sc, 46 * sc
    R = 42 * sc
    lobes = []
    for i in range(10):
        a = (i / 10.0) * math.tau + 0.18
        rr = R * (0.95 + 0.10 * rnd.uniform(-1, 1))
        lobes.append((cx + math.cos(a) * R * 0.62, cy + math.sin(a) * R * 0.56,
                      R * (0.40 + 0.10 * rnd.uniform(-1, 1))))
    for i in range(4):
        a = (i / 4.0) * math.tau + 0.9
        lobes.append((cx + math.cos(a) * R * 0.26, cy + math.sin(a) * R * 0.22, R * 0.34))

    # 底色：先铺一层中间调，保证簇之间没有透明缝
    base = _lobed_mask(S, cx, cy, R, random.Random(seed + 1))
    tint = Image.new("RGBA", (S, S), LEAF[1] + (255,))
    im.paste(tint, (0, 0), base)

    for (lx, ly, lr) in lobes:
        lit = 0.5 - ((lx - cx) / R * 0.55 + (ly - cy) / R * 0.55)
        tone = 1 + int(round(max(0.0, min(1.0, lit)) * 3))
        tone = max(1, min(4, tone))
        # 簇本体
        d.ellipse([lx - lr, ly - lr * 0.92, lx + lr, ly + lr * 0.92], fill=LEAF[tone])
        # 簇左上亮面
        hr = lr * 0.50
        d.ellipse([lx - lr * 0.34 - hr, ly - lr * 0.36 - hr * 0.9,
                   lx - lr * 0.34 + hr, ly - lr * 0.36 + hr * 0.9],
                  fill=LEAF[min(4, tone + 1)])
        # 簇右下暗面：簇与簇之间因此出现「缝」
        sr = lr * 0.58
        d.ellipse([lx + lr * 0.30 - sr, ly + lr * 0.30 - sr * 0.9,
                   lx + lr * 0.30 + sr, ly + lr * 0.30 + sr * 0.9],
                  fill=LEAF[max(0, tone - 2)])

    # ---------- 冠下漏光洞：透出背后地面，球不会有的东西 ----------
    for (hx, hy, hr) in ((38, 62, 3.4), (70, 60, 3.0), (56, 70, 2.6)):
        d.ellipse([(hx - hr) * sc, (hy - hr * 0.9) * sc,
                   (hx + hr) * sc, (hy + hr * 0.9) * sc], fill=(0, 0, 0, 0))

    # ---------- 冠沿按分瓣遮罩收边 + 描边 ----------
    alpha = im.split()[3]
    alpha = Image.composite(alpha, Image.new("L", (S, S), 0), base)
    im.putalpha(alpha)
    al = alpha.load()
    out = im.copy()
    o = out.load()
    for y in range(S):
        for x in range(S):
            if al[x, y] > 127:
                continue
            near = False
            for ox, oy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + ox, y + oy
                if 0 <= nx < S and 0 <= ny < S and al[nx, ny] > 127:
                    near = True
                    break
            if near:
                o[x, y] = OUTLINE + (255,)

    # ---------- 放大回目标尺寸（NEAREST 才有块感）----------
    final = out.resize((size, size), Image.NEAREST)
    return final


def main():
    write = "--write" in sys.argv
    made = []
    for size, path in SIZES.items():
        im = draw_tree(size)
        cols = len({q[:3] for q in im.getdata() if q[3] > 127})
        print(f"{size}: colors={cols}")
        made.append(im)
        if write:
            im.save(path)
            print("write", path)
    pad = 20
    sheet = Image.new("RGBA", (sum(i.width for i in made) + pad * (len(made) + 1),
                               max(i.height for i in made) + pad * 2), (40, 40, 40, 255))
    x = pad
    for im in made:
        sheet.alpha_composite(im, (x, pad))
        x += im.width + pad
    sheet.save("lab/_shots/_tree_draw.png")
    print("-> lab/_shots/_tree_draw.png")


if __name__ == "__main__":
    main()