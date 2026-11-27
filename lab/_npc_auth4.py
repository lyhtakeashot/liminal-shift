# -*- coding: utf-8 -*-
"""NPC 逐格手绘 v3：按主角实测比例（头 13 行宽 15、躯干 13 宽、腿 y25 分叉）重构，
每个角色独立造型 + 三阶明暗 + 服装细节。画布 32x32，脚底 y=31，默认朝左。
"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image

W = H = 32
OUT = (28, 24, 20, 255)
SKIN = (222, 180, 146, 255)
SKIN_S = (186, 142, 110, 255)
SKIN_D = (152, 110, 82, 255)


def t(c, k):
    return (max(0, min(255, int(c[0] * k))), max(0, min(255, int(c[1] * k))),
            max(0, min(255, int(c[2] * k))), 255)


class C:
    def __init__(self):
        self.im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        self.px = self.im.load()

    def p(self, x, y, c):
        if 0 <= x < W and 0 <= y < H and c is not None:
            self.px[x, y] = c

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
                    dst[nx, ny] = OUT
    return out


def body(s, top, bot, w0, w1, c, cx=16):
    """躯干：上宽下窄，左缘阴影，肩线提亮。"""
    for y in range(top, bot + 1):
        k = (y - top) / max(1, bot - top)
        w = int(round(w0 + (w1 - w0) * k))
        s.h(y, cx - w, cx + w, c)
        s.p(cx - w, y, t(c, 0.86))
    s.h(top, cx - w0 - 1, cx + w0 + 1, t(c, 1.12))   # 肩帽
    for x in (cx - w0 - 1, cx + w0 + 1):
        s.p(x, top + 1, t(c, 0.8))
    s.h(top - 1, cx - 1, cx + 1, SKIN_S)              # 脖子
    s.p(cx - 2, top, SKIN_S); s.p(cx + 2, top, SKIN_S)


def legs(s, y_top, c, split=2, cx=16, shoe=OUT, w=3):
    """两条腿 + 鞋，中间留缝。"""
    s.r(cx - w - 2, y_top, cx - 1 - split // 2, 29, c)
    s.r(cx + 1 + split // 2, y_top, cx + w + 2, 29, c)
    s.v(cx - w - 2, y_top, 29, t(c, 0.85))
    s.v(cx + w + 2, y_top, 29, t(c, 0.85))
    s.r(cx - w - 2, 30, cx - 1, 31, shoe)
    s.r(cx + 1, 30, cx + w + 2, 31, shoe)
    s.h(30, cx - w - 2, cx - 1, t(shoe, 1.5))
    s.h(30, cx + 1, cx + w + 2, t(shoe, 1.5))


def head(s, y0, hh, hw, cx=16, skin=SKIN):
    """头：圆角，右侧（后脑）阴影，眼窝/鼻影。"""
    s.r(cx - hw + 1, y0, cx + hw - 1, y0 + hh - 1, skin)
    s.h(y0, cx - hw + 2, cx + hw - 2, skin)
    s.p(cx - hw + 1, y0, None); s.p(cx + hw - 1, y0, None)
    for y in range(y0 + 1, y0 + hh):
        s.p(cx + hw - 1, y, SKIN_S)
        s.p(cx + hw - 2, y, SKIN_S)
    s.h(y0 + hh - 1, cx - hw + 2, cx + hw - 1, SKIN_S)
    return y0 + hh - 1


def eyes(s, x1, x2, y):
    for x in (x1, x2):
        s.p(x, y, OUT); s.p(x, y + 1, OUT)
        s.p(x, y - 1, SKIN_D)          # 眉/眼窝
    s.p(x1 + 1, y + 2, SKIN_D)         # 鼻影
    s.p(x2, y + 3, SKIN_S)


# ---------------- 角色 ----------------
def w1():
    """老妇：灰头巾包到肩、驼背、双手交叠、宽裤。最矮（头低 1）。"""
    NAVY, NAVY2 = (58, 72, 104, 255), (36, 48, 74, 255)
    s = C()
    legs(s, 25, NAVY2, w=4)
    body(s, 14, 24, 6, 5, NAVY)
    # 袖子 + 交叠的手
    s.v(10, 15, 22, t(NAVY, 0.82)); s.v(22, 15, 22, t(NAVY, 0.7))
    s.r(11, 22, 21, 23, SKIN)
    s.h(23, 11, 21, SKIN_S)
    s.p(13, 22, SKIN_S); s.p(17, 22, SKIN_S)
    # 头（低 1 行、偏左 1）
    cy = 1
    head(s, cy, 12, 5, cx=15)
    eyes(s, 11, 14, cy + 4)
    # 头巾：整块包住，露脸口，右侧垂布到肩
    s.r(8, 0 + cy, 21, 5 + cy, (156, 154, 146, 255))
    s.h(cy, 9, 20, (176, 174, 166, 255))
    s.h(cy + 1, 9, 20, (140, 138, 132, 255))
    s.r(15, 4 + cy, 20, 10, (156, 154, 146, 255))
    s.r(15, 10 + cy, 19, 16, (134, 132, 126, 255))   # 垂布
    s.r(9, 6 + cy, 14, 12 + cy, SKIN)                 # 露出的脸
    s.r(9, 12 + cy, 14, 12 + cy, SKIN_S)
    eyes(s, 11, 13, cy + 8)
    # 棉袄细节：盘扣 + 补丁
    s.p(15, 16, (212, 204, 180, 255)); s.p(15, 19, (212, 204, 180, 255))
    s.r(19, 18, 20, 19, (44, 54, 80, 255))
    s.h(15, 10, 22, t(NAVY, 1.12))
    return outline(s.im)


def w2():
    """中年妇：黑发盘髻、靛紫夹袄、白围裙、挺直匀称。"""
    IND, IND2 = (80, 72, 116, 255), (54, 48, 84, 255)
    s = C()
    legs(s, 25, IND2, w=3)
    body(s, 14, 23, 5, 5, IND)
    # 长袖
    s.v(11, 15, 22, t(IND, 0.84)); s.v(21, 15, 22, t(IND, 0.7))
    s.h(23, 11, 21, t(IND, 0.9))
    s.r(10, 22, 11, 23, SKIN); s.r(21, 22, 22, 23, SKIN)
    # 头
    head(s, 1, 12, 5, cx=16)
    eyes(s, 12, 15, 5)
    # 黑发 + 发髻
    s.r(10, 1, 22, 6, (46, 40, 44, 255))
    s.h(1, 11, 21, (66, 58, 64, 255))
    s.h(2, 11, 21, (36, 30, 34, 255))
    s.r(10, 4, 10, 9, (46, 40, 44, 255))
    s.ell(20, 2, 3, 2, (46, 40, 44, 255))            # 发髻
    s.ell(20, 1, 2, 1, (66, 58, 64, 255))
    s.r(11, 6, 15, 12, SKIN)                          # 脸
    s.r(11, 12, 15, 12, SKIN_S)
    eyes(s, 12, 14, 8)
    # 白围裙
    s.r(12, 17, 20, 29, (208, 200, 178, 255))
    s.h(17, 12, 20, (176, 166, 144, 255))
    s.v(16, 18, 28, (176, 166, 144, 255))
    s.r(12, 29, 20, 29, (176, 166, 144, 255))
    # 领口
    s.p(16, 14, (208, 200, 178, 255)); s.p(17, 14, (208, 200, 178, 255))
    return outline(s.im)


def m1():
    """壮年男：宽肩、短寸头、土黄褂、挽袖露前臂、最高。"""
    OCH, OCH2 = (160, 134, 82, 255), (124, 102, 60, 255)
    s = C()
    legs(s, 25, (92, 88, 78, 255), w=4)
    # 宽肩：肩线比躯干宽 2
    s.h(13, 9, 23, t(OCH, 1.1))
    body(s, 14, 23, 7, 6, OCH)
    s.h(13, 9, 23, t(OCH, 1.15))
    # 挽袖：上臂黄、前臂露肤
    s.v(9, 14, 18, OCH2); s.v(23, 14, 18, t(OCH, 0.66))
    s.v(9, 19, 23, SKIN); s.v(23, 19, 23, SKIN_S)
    s.r(8, 19, 9, 20, SKIN); s.r(23, 19, 24, 20, SKIN_S)
    # 腰带
    s.h(24, 10, 22, (114, 90, 56, 255))
    s.p(15, 24, (150, 124, 80, 255)); s.p(16, 24, (150, 124, 80, 255))
    # 头 + 寸头
    head(s, 1, 12, 6, cx=16)
    eyes(s, 12, 16, 6)
    s.r(9, 0, 23, 3, (58, 46, 36, 255))               # 寸头
    s.h(0, 10, 22, (78, 62, 46, 255))
    s.h(3, 9, 23, (44, 34, 26, 255))                  # 发际线阴影
    s.r(9, 3, 10, 8, (58, 46, 36, 255))               # 鬓角
    s.r(22, 3, 23, 8, (58, 46, 36, 255))
    # 门襟 + 补丁
    s.v(16, 14, 23, OCH2)
    s.r(11, 18, 12, 19, (132, 108, 64, 255))
    return outline(s.im)


def m2():
    """老汉：矮、驼背（头低 3、偏左 2）、花白发+白胡、手杖、长衫。"""
    ROBE, ROBE2 = (88, 84, 76, 255), (66, 62, 56, 255)
    s = C()
    legs(s, 27, ROBE2, w=3)
    body(s, 16, 27, 6, 6, ROBE)
    s.v(10, 17, 26, t(ROBE, 0.84)); s.v(22, 17, 26, t(ROBE, 0.72))
    s.v(16, 16, 27, t(ROBE, 0.88))
    # 头（低 + 前倾）
    head(s, 4, 11, 5, cx=14)
    s.r(8, 3, 20, 7, (170, 168, 160, 255))            # 花白发
    s.h(3, 9, 19, (192, 190, 182, 255))
    s.r(8, 7, 13, 13, SKIN)                            # 脸
    s.r(8, 13, 13, 13, SKIN_S)
    eyes(s, 10, 12, 9)
    s.r(8, 13, 13, 15, (206, 204, 196, 255))           # 白胡
    s.h(15, 9, 12, (222, 220, 212, 255))
    # 手杖
    s.v(6, 18, 31, (100, 76, 56, 255))
    s.r(5, 17, 7, 17, (100, 76, 56, 255))
    s.r(6, 31, 6, 31, (60, 44, 32, 255))
    # 扶杖的手
    s.r(7, 20, 9, 22, SKIN)
    return outline(s.im)


def w3():
    """老年妇：白发齐肩、灰开衫敞露内衫、抱臂、最高最瘦。"""
    KD, KD2 = (116, 112, 104, 255), (90, 86, 80, 255)
    s = C()
    legs(s, 25, (88, 84, 78, 255), w=3)
    body(s, 14, 24, 5, 4, KD)
    s.v(11, 15, 23, t(KD, 0.84)); s.v(21, 15, 23, t(KD, 0.7))
    # 内衫 + 两片襟
    s.r(14, 14, 18, 24, (212, 204, 182, 255))
    s.v(13, 15, 23, KD2); s.v(19, 15, 23, KD2)
    # 抱臂
    s.r(11, 20, 21, 22, KD)
    s.h(20, 11, 21, t(KD, 1.1))
    s.r(14, 20, 18, 22, SKIN)
    s.h(22, 14, 18, SKIN_S)
    # 头 + 白发
    head(s, 1, 12, 5, cx=16)
    eyes(s, 12, 15, 5)
    s.r(10, 0, 22, 8, (228, 226, 216, 255))
    s.h(0, 11, 21, (242, 240, 230, 255))
    s.h(1, 11, 21, (208, 206, 196, 255))
    s.r(10, 4, 10, 12, (228, 226, 216, 255))          # 鬓边垂发
    s.r(21, 4, 22, 12, (204, 202, 192, 255))
    s.r(11, 5, 15, 12, SKIN)
    s.r(11, 12, 15, 12, SKIN_S)
    eyes(s, 12, 14, 7)
    return outline(s.im)


def m3():
    """老农：草帽（最宽轮廓 24）、墨绿短褂、卷裤脚、补丁。"""
    GR, GR2 = (80, 98, 68, 255), (58, 74, 52, 255)
    s = C()
    legs(s, 25, (98, 94, 84, 255), w=4)
    body(s, 15, 24, 6, 5, GR)
    s.v(10, 16, 23, t(GR, 0.84)); s.v(22, 16, 23, t(GR, 0.7))
    s.r(9, 22, 10, 24, SKIN); s.r(22, 22, 24, 24, SKIN_S)   # 手
    s.h(25, 12, 20, (156, 148, 128, 255))                   # 卷裤脚
    s.h(26, 12, 20, (140, 132, 114, 255))
    s.h(24, 10, 22, (112, 88, 56, 255))                     # 腰带
    # 头
    head(s, 2, 11, 5, cx=16)
    s.r(10, 2, 22, 8, (204, 176, 112, 255))                 # 帽檐下的头顶遮光
    # 草帽
    s.h(4, 4, 27, (204, 176, 112, 255))
    s.h(5, 4, 27, (166, 140, 82, 255))
    s.h(3, 6, 25, (204, 176, 112, 255))
    s.r(10, 0, 21, 3, (204, 176, 112, 255))
    s.h(0, 11, 20, (222, 194, 130, 255))
    s.h(2, 10, 21, (166, 140, 82, 255))
    # 脸（帽檐下）
    s.r(10, 6, 21, 12, SKIN)
    s.r(10, 12, 21, 12, SKIN_S)
    s.h(6, 10, 21, (166, 148, 108, 255))                    # 帽檐投影
    eyes(s, 12, 16, 8)
    # 补丁 + 门襟
    s.v(16, 15, 24, GR2)
    s.r(11, 18, 12, 19, (62, 78, 54, 255))
    return outline(s.im)


CHARS = {"w1": w1, "w2": w2, "m1": m1, "m2": m2, "w3": w3, "m3": m3}

if __name__ == "__main__":
    write = "--write" in sys.argv
    imgs = {}
    for k, fn in CHARS.items():
        im = fn()
        imgs[k] = im
        ys = [y for y in range(H) for x in range(W) if im.getpixel((x, y))[3] > 0]
        xs = [x for y in range(H) for x in range(W) if im.getpixel((x, y))[3] > 0]
        print(f"{k}: h={max(ys)-min(ys)+1} w={max(xs)-min(xs)+1} top={min(ys)} px={len(ys)}")
        if write:
            im.save(f"assets/npc/{k}.png")

    hero = Image.open("美术资产/主角/Sprite-主角-Sheet.png").convert("RGBA")
    hf = hero.crop((9 * 32, 0, 10 * 32, 32)).transpose(Image.FLIP_LEFT_RIGHT)
    order = ["hero", "w1", "w2", "m1", "m2", "w3", "m3"]
    Z = 8
    sheet = Image.new("RGBA", (32 * Z * len(order) + 8 * (len(order) - 1), 32 * Z), (58, 62, 50, 255))
    for i, k in enumerate(order):
        im = hf if k == "hero" else imgs[k]
        sheet.alpha_composite(im.resize((32 * Z, 32 * Z), Image.NEAREST), (i * (32 * Z + 8), 0))
    sheet.convert("RGB").save("lab/_shots/_auth_v3.png")
    print("sheet -> lab/_shots/_auth_v3.png")