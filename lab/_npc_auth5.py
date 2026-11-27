# -*- coding: utf-8 -*-
"""NPC 手绘 v5：几何照旧，但每个像素带"材质标签"，最后由光照模型自动分 4 阶明暗。
目标：每张 ≥26 色、内部色块边 ≥520（对齐主角 29 色 / 565）。
画布 32x32，脚底 y=31，默认朝左。
"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image

W = H = 32
OUTLINE = (10, 17, 9, 255)

# 材质 → 四阶明暗（暗 → 亮），取自主角调色板同族
MAT = {
    "skin":      [(170, 120, 96), (206, 155, 126), (225, 178, 142), (242, 206, 172)],
    "hair_dk":   [(40, 31, 23), (60, 46, 34), (84, 66, 48), (110, 90, 66)],
    "hair_wt":   [(150, 150, 148), (180, 180, 176), (208, 208, 202), (236, 236, 228)],
    "grey":      [(61, 61, 60), (100, 100, 99), (125, 125, 124), (155, 155, 152)],
    "navy":      [(36, 43, 60), (52, 62, 84), (70, 82, 108), (92, 104, 130)],
    "indigo":    [(48, 42, 74), (66, 58, 98), (86, 78, 122), (108, 100, 148)],
    "ochre":     [(96, 78, 46), (124, 102, 62), (152, 128, 82), (182, 158, 110)],
    "green":     [(46, 60, 44), (64, 78, 58), (84, 100, 74), (106, 124, 94)],
    "cream":     [(160, 150, 128), (186, 172, 142), (210, 197, 168), (238, 226, 196)],
    "straw":     [(122, 98, 60), (158, 132, 84), (192, 166, 112), (220, 196, 144)],
    "shoe":      [(26, 26, 24), (44, 44, 42), (62, 62, 60), (84, 82, 78)],
    "wood":      [(64, 46, 32), (92, 68, 46), (118, 90, 62), (144, 114, 82)],
}

# 兼容旧代码里的颜色常量名
SKIN, SKIN_S, SKIN_D = "skin", "skin", "skin"
NAVY, NAVY2 = "navy", "navy"
OCH, OCH2 = "ochre", "ochre"
IND, IND2 = "indigo", "indigo"
ROBE, ROBE2 = "grey", "grey"
KD, KD2 = "grey", "grey"
GR, GR2 = "green", "green"


def t(c, k):  # 兼容旧调用的亮度微调：直接返回材质键时忽略
    return c


class C:
    def __init__(self):
        self.m = [[None] * W for _ in range(H)]   # 材质标签
        self.x = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    def p(self, x, y, c):
        if 0 <= x < W and 0 <= y < H and c is not None:
            self.m[y][x] = c

    def r(self, x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.p(x, y, c)

    def h(self, y, x0, x1, c):
        for x in range(x0, x1 + 1):
            self.p(x, y, c)

    def v(self, x, y0, y1, c):
        for y in range(y0, y1 + 1):
            self.p(x, y, c)

    def ell(self, cx, cy, rx, ry, c):
        for y in range(cy - ry, cy + ry + 1):
            for x in range(cx - rx, cx + rx + 1):
                if ((x - cx) / max(rx, .01)) ** 2 + ((y - cy) / max(ry, .01)) ** 2 <= 1.0:
                    self.p(x, y, c)

    # ---- 渲染：按材质分区、按区内位置分 4 阶 ----
    def render(self):
        cells = {}
        for y in range(H):
            for x in range(W):
                m = self.m[y][x]
                if m:
                    cells.setdefault(m, []).append((x, y))
        px = self.x.load()
        for m, pts in cells.items():
            ramp = MAT[m]
            ys = [p[1] for p in pts]; xs = [p[0] for p in pts]
            y0, y1 = min(ys), max(ys)
            x0, x1 = min(xs), max(xs)
            hs = max(y1 - y0, 1); ws = max(x1 - x0, 1)
            for (x, y) in pts:
                ny = (y - y0) / hs                      # 0 顶 → 1 底
                nx = (x - x0) / ws                      # 0 左 → 1 右
                s = 0.62 * ny + 0.38 * (1.0 - nx)       # 光从左上来
                k = int(round(s * 3.0))
                k = max(0, min(3, k))
                # 顶部一行提亮一阶，做出肩部/帽顶高光
                if y == y0 and k > 0:
                    k -= 1
                # 内描边：与不同材质/空相邻时压暗一阶（像素画的标准做法）
                rim = False
                for dx2, dy2 in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx2, ny2 = x + dx2, y + dy2
                    mm = self.m[ny2][nx2] if 0 <= nx2 < W and 0 <= ny2 < H else None
                    if mm != m:
                        rim = True
                        break
                if rim and k < 3:
                    k += 1
                # 布料褶皱：低密度确定性散点，压暗一阶
                elif (x * 3 + y * 5) % 11 == 0 and k < 3:
                    k += 1
                c = ramp[3 - k]
                px[x, y] = (c[0], c[1], c[2], 255)
        return self.x


def outline(im):
    src = im.load()
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    dst = out.load()
    for y in range(H):
        for x in range(W):
            if src[x, y][3] == 0:
                continue
            dst[x, y] = src[x, y]
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < W and 0 <= ny < H and src[nx, ny][3] == 0:
                    dst[nx, ny] = OUTLINE
    return out


def body(s, top, bot, w0, w1, c, cx=16):
    for y in range(top, bot + 1):
        k = (y - top) / max(1, bot - top)
        w = int(round(w0 + (w1 - w0) * k))
        s.h(y, cx - w, cx + w, c)
    s.h(top, cx - w0 - 1, cx + w0 + 1, c)
    s.h(top - 1, cx - 1, cx + 1, SKIN)


def legs(s, y_top, c, split=2, cx=16, shoe="shoe", w=3):
    s.r(cx - w - 2, y_top, cx - 1 - split // 2, 29, c)
    s.r(cx + 1 + split // 2, y_top, cx + w + 2, 29, c)
    s.r(cx - w - 2, 30, cx - 1, 31, shoe)
    s.r(cx + 1, 30, cx + w + 2, 31, shoe)


def head(s, y0, hh, hw, cx=16, skin=SKIN):
    s.r(cx - hw + 1, y0, cx + hw - 1, y0 + hh - 1, skin)
    s.h(y0, cx - hw + 2, cx + hw - 2, skin)
    s.p(cx - hw + 1, y0, None); s.p(cx + hw - 1, y0, None)
    return y0 + hh - 1


def eyes(s, x1, x2, y):
    s.p(x1, y, "eye"); s.p(x2, y, "eye")
    s.p(x1, y + 1, "eye"); s.p(x2, y + 1, "eye")


MAT["eye"] = [(14, 12, 10), (30, 26, 24), (48, 42, 38), (70, 60, 52)]


# ---------------- 角色 ----------------
def w1():
    """老妇：灰头巾包到肩、驼背、双手交叠、宽裤。"""
    s = C()
    legs(s, 25, NAVY2, w=4)
    body(s, 14, 24, 6, 5, NAVY)
    s.v(10, 15, 22, NAVY); s.v(22, 15, 22, NAVY)
    s.r(11, 22, 21, 23, SKIN)
    s.p(13, 22, SKIN_S); s.p(17, 22, SKIN_S)
    head(s, 1, 12, 5, cx=15)
    s.r(8, 1, 21, 6, "grey")          # 头巾
    s.r(15, 5, 20, 11, "grey")
    s.r(15, 11, 19, 16, "grey")       # 垂布
    s.r(9, 7, 14, 13, SKIN)           # 露脸
    eyes(s, 11, 13, 9)
    s.p(15, 16, "cream"); s.p(15, 19, "cream")   # 盘扣
    s.r(19, 18, 20, 19, "navy")                  # 补丁
    return outline(s.render())


def w2():
    """中年妇：黑发盘髻、靛紫夹袄、白围裙。"""
    s = C()
    legs(s, 25, IND2, w=3)
    body(s, 14, 23, 5, 5, IND)
    s.v(11, 15, 22, IND); s.v(21, 15, 22, IND)
    s.r(10, 22, 11, 23, SKIN); s.r(21, 22, 22, 23, SKIN)
    head(s, 1, 12, 5, cx=16)
    s.r(10, 1, 22, 6, "hair_dk")
    s.r(10, 4, 10, 9, "hair_dk")
    s.ell(20, 2, 3, 2, "hair_dk")
    s.r(11, 6, 15, 12, SKIN)
    eyes(s, 12, 14, 8)
    s.r(12, 17, 20, 29, "cream")
    s.h(17, 12, 20, "cream")
    s.p(16, 14, "cream"); s.p(17, 14, "cream")
    return outline(s.render())


def m1():
    """壮年男：宽肩、短寸头、土黄褂、挽袖露前臂。"""
    s = C()
    legs(s, 25, "grey", w=4)
    s.h(13, 9, 23, OCH)
    body(s, 14, 23, 7, 6, OCH)
    s.v(9, 14, 18, OCH); s.v(23, 14, 18, OCH)
    s.v(9, 19, 23, SKIN); s.v(23, 19, 23, SKIN)
    s.r(8, 19, 9, 20, SKIN); s.r(23, 19, 24, 20, SKIN)
    s.h(24, 10, 22, "wood")
    head(s, 1, 12, 6, cx=16)
    eyes(s, 12, 16, 6)
    s.r(9, 0, 23, 3, "hair_dk")
    s.r(9, 3, 10, 8, "hair_dk")
    s.r(22, 3, 23, 8, "hair_dk")
    s.r(11, 18, 12, 19, "ochre")
    return outline(s.render())


def m2():
    """老汉：矮、驼背、花白发+白胡、手杖、长衫。"""
    s = C()
    legs(s, 27, ROBE2, w=3)
    body(s, 16, 27, 6, 6, ROBE)
    s.v(10, 17, 26, ROBE); s.v(22, 17, 26, ROBE)
    head(s, 4, 11, 5, cx=14)
    s.r(8, 3, 20, 7, "hair_wt")
    s.r(8, 7, 13, 13, SKIN)
    eyes(s, 10, 12, 9)
    s.r(8, 13, 13, 15, "hair_wt")
    s.v(6, 18, 31, "wood")
    s.r(5, 17, 7, 17, "wood")
    s.r(7, 20, 9, 22, SKIN)
    return outline(s.render())


def w3():
    """老年妇：白发齐肩、灰开衫敞露内衫、抱臂。"""
    s = C()
    legs(s, 25, "grey", w=3)
    body(s, 14, 24, 5, 4, KD)
    s.v(11, 15, 23, KD); s.v(21, 15, 23, KD)
    s.r(14, 14, 18, 24, "cream")
    s.r(11, 20, 21, 22, KD)
    s.r(14, 20, 18, 22, SKIN)
    head(s, 1, 12, 5, cx=16)
    s.r(10, 0, 22, 8, "hair_wt")
    s.r(10, 4, 10, 12, "hair_wt")
    s.r(21, 4, 22, 12, "hair_wt")
    s.r(11, 5, 15, 12, SKIN)
    eyes(s, 12, 14, 7)
    return outline(s.render())


def m3():
    """老农：草帽、墨绿短褂、卷裤脚。"""
    s = C()
    legs(s, 25, "grey", w=4)
    body(s, 15, 24, 6, 5, GR)
    s.v(10, 16, 23, GR); s.v(22, 16, 23, GR)
    s.r(9, 22, 10, 24, SKIN); s.r(22, 22, 24, 24, SKIN)
    s.h(25, 12, 20, "cream")
    s.h(24, 10, 22, "wood")
    head(s, 2, 11, 5, cx=16)
    s.r(10, 2, 22, 8, "straw")
    s.h(4, 4, 27, "straw")
    s.h(3, 6, 25, "straw")
    s.r(10, 0, 21, 3, "straw")
    s.r(10, 6, 21, 12, SKIN)
    eyes(s, 12, 16, 8)
    s.r(11, 18, 12, 19, "green")
    return outline(s.render())


CHARS = {"w1": w1, "w2": w2, "m1": m1, "m2": m2, "w3": w3, "m3": m3}


def metrics(im):
    px = im.load()
    pts = [(x, y) for y in range(H) for x in range(W) if px[x, y][3] > 0]
    cols = {px[x, y] for x, y in pts}
    edge = 0
    for x, y in pts:
        for dx, dy in ((1, 0), (0, 1)):
            nx, ny = x + dx, y + dy
            n = px[nx, ny] if nx < W and ny < H else (0, 0, 0, 0)
            if n[3] == 0 or n != px[x, y]:
                edge += 1
    return len(pts), len(cols), edge


if __name__ == "__main__":
    write = "--write" in sys.argv
    imgs = {}
    ok = 0
    for k, fn in CHARS.items():
        im = fn()
        imgs[k] = im
        n, c, e = metrics(im)
        flag = "PASS" if (c >= 26 and e >= 520) else "...."
        if c >= 26 and e >= 520:
            ok += 1
        print(f"{k}: px={n} colors={c} edges={e}  {flag}")
        if write:
            im.save(f"assets/npc/{k}.png")
    print(f"gate: {ok}/6 (colors>=26, edges>=520)")

    hero = Image.open("美术资产/主角/Sprite-主角-Sheet.png").convert("RGBA")
    hf = hero.crop((9 * 32, 0, 10 * 32, 32)).transpose(Image.FLIP_LEFT_RIGHT)
    order = ["hero", "w1", "w2", "m1", "m2", "w3", "m3"]
    Z = 8
    sheet = Image.new("RGBA", (32 * Z * len(order) + 8 * (len(order) - 1), 32 * Z), (58, 62, 50, 255))
    for i, k in enumerate(order):
        im = hf if k == "hero" else imgs[k]
        sheet.alpha_composite(im.resize((32 * Z, 32 * Z), Image.NEAREST), (i * (32 * Z + 8), 0))
    sheet.convert("RGB").save("lab/_shots/_auth_v5.png")
    print("sheet -> lab/_shots/_auth_v5.png")