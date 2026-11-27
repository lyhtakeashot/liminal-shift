# -*- coding: utf-8 -*-
"""NPC 逐格手绘 v2：共用人体构造器 + 每人不同的剪影参数。
画布 32x32，脚底 y=31，默认朝左。
用法：python lab/_npc_auth2.py [--write]
"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image

W = H = 32
OUT = (26, 23, 20, 255)
SKIN = (216, 174, 140, 255)
SKIN_S = (178, 134, 102, 255)
SKIN_D = (146, 106, 78, 255)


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

    def ell(self, cx, cy, rx, ry, c):
        for y in range(cy - ry, cy + ry + 1):
            for x in range(cx - rx, cx + rx + 1):
                if ((x - cx) / max(rx, .01)) ** 2 + ((y - cy) / max(ry, .01)) ** 2 <= 1.0:
                    self.p(x, y, c)


def mix(c, k):
    return (max(0, min(255, int(c[0] * k))), max(0, min(255, int(c[1] * k))),
            max(0, min(255, int(c[2] * k))), 255)


def person(leg_top, leg_w, leg_c, body_y0, body_y1, body_w, body_c,
           head_y, head_w, head_h, cx=15, skin=SKIN, arm_c=None,
           head_dx=0, shoe_c=OUT):
    """画一具身体：腿 → 躯干(上宽下窄) → 手臂 → 头 → 脸。"""
    s = C()
    lw = leg_w
    lx0, lx1 = cx - lw, cx + lw
    # 鞋（比腿宽 1px，2 行）
    s.r(lx0 - 1, 30, lx0 + lw - 2, 31, shoe_c)
    s.r(lx1 - lw + 2, 30, lx1 + 1, 31, shoe_c)
    # 腿（中间留缝）
    s.r(lx0, leg_top, cx - 1, 29, leg_c)
    s.r(cx + 1, leg_top, lx1, 29, leg_c)
    for y in range(leg_top, 30):
        s.p(cx, y, mix(leg_c, 0.8))
    # 裤/裙下摆压一行阴影
    s.h(leg_top, lx0, lx1, mix(leg_c, 0.82))
    # 躯干：上宽下窄
    for y in range(body_y0, body_y1 + 1):
        t = (y - body_y0) / max(1, body_y1 - body_y0)
        w = int(round(body_w - 1.5 * t))
        s.h(y, cx - w, cx + w, body_c)
        s.p(cx - w, y, mix(body_c, 0.88))      # 左缘阴影（朝左，光从右来）
    s.h(body_y0, cx - body_w, cx + body_w, mix(body_c, 1.10))   # 肩线提亮
    s.p(cx, body_y0, None)
    # 门襟 / 中线
    s.r(cx - 1, body_y0 + 1, cx - 1, body_y1, mix(body_c, 0.86))
    # 手臂
    ac = arm_c or body_c
    for y in range(body_y0 + 1, body_y1):
        s.p(cx - body_w + 1, y, mix(ac, 0.9))
        s.p(cx + body_w - 1, y, mix(ac, 0.78))
    # 手
    s.r(cx - body_w + 1, body_y1 - 1, cx - body_w + 1, body_y1, skin)
    s.r(cx + body_w - 1, body_y1 - 1, cx + body_w - 1, body_y1, skin)
    # 脖子
    s.r(cx - 1 + head_dx, body_y0 - 1, cx + head_dx, body_y0 - 1, skin) if False else None
    # 头（圆角矩形）
    hx = cx + head_dx
    s.r(hx - head_w, head_y + 1, hx + head_w, head_y + head_h - 1, skin)
    s.h(head_y, hx - head_w + 1, hx + head_w - 1, skin)
    s.p(hx - head_w, head_y, None)
    s.p(hx + head_w, head_y, None)
    # 脸：左侧受光 → 右侧（后脑）阴影
    for y in range(head_y + 1, head_y + head_h):
        s.p(hx + head_w, y, SKIN_S)
        s.p(hx + head_w - 1, y, SKIN_S)
    s.h(head_y + head_h - 1, hx - head_w + 1, hx + head_w, SKIN_S)
    # 眼睛（左前方，朝左）
    ey = head_y + 3
    s.p(hx - 1, ey, OUT)
    s.p(hx - 4, ey, OUT)
    s.p(hx - 4, ey + 1, SKIN_D)                      # 眼窝阴影
    s.p(hx - 3, head_y + head_h - 3, SKIN_D)         # 鼻影
    return s


def finish(s, name):
    im = s.im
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
    out.save(f"lab/_shots/_one_{name}.png") if False else None
    return out


# ---------- 六个人 ----------
def w1():
    """老妇 1：灰头巾+垂布、佝偻、双手交叠在身前、极宽裤、最矮（30）。"""
    NAVY, NAVY2 = (54, 68, 98, 255), (34, 46, 70, 255)
    s = person(24, 5, NAVY2, 15, 23, 6, NAVY, 6, 5, 8, cx=15, head_dx=-1)
    c = s.im.load()
    # 头巾整个包住头 + 垂到肩
    s.r(8, 5, 20, 11, (152, 150, 142, 255))
    s.r(8, 5, 20, 5, (170, 168, 160, 255))
    s.r(16, 12, 20, 16, (132, 130, 124, 255))     # 垂布
    s.r(9, 8, 14, 13, SKIN)                        # 露脸
    s.p(11, 10, OUT); s.p(14, 10, OUT)
    s.r(9, 13, 14, 13, SKIN_S)
    # 补丁 + 盘扣
    s.r(18, 18, 19, 19, (40, 52, 78, 255))
    s.r(13, 17, 14, 17, (208, 200, 176, 255))
    # 双手交叠
    s.r(12, 22, 18, 23, SKIN)
    s.r(12, 23, 18, 23, SKIN_S)
    return finish(s, "w1")


def w2():
    """中年妇：盘发髻、靛紫外衫、白围裙、挺直、比例最匀称。"""
    IND, IND2 = (76, 70, 112, 255), (52, 48, 82, 255)
    s = person(25, 4, IND2, 14, 22, 5, IND, 5, 4, 9, cx=15)
    # 发
    s.r(10, 3, 20, 9, (44, 38, 44, 255))
    s.h(3, 12, 18, (58, 50, 58, 255))
    s.ell(18, 4, 2, 2, (44, 38, 44, 255))          # 发髻
    s.r(10, 6, 15, 12, SKIN)                       # 脸
    s.p(12, 8, OUT); s.p(15, 8, OUT)
    s.r(10, 12, 15, 12, SKIN_S)
    # 领口内衬
    s.r(14, 14, 16, 16, (206, 198, 176, 255))
    # 围裙
    s.r(11, 18, 19, 29, (206, 198, 176, 255))
    s.h(18, 11, 19, (172, 162, 140, 255))
    s.r(15, 19, 15, 28, (172, 162, 140, 255))      # 褶
    return finish(s, "w2")


def m1():
    """壮年男：宽肩、短寸头、土黄褂、挽袖露前臂、最高最壮。"""
    OCH, OCH2 = (156, 130, 80, 255), (122, 100, 60, 255)
    s = person(25, 5, (88, 84, 76, 255), 14, 23, 7, OCH, 4, 5, 9, cx=15)
    # 短寸头（贴头皮的方顶）
    s.r(9, 3, 21, 6, (56, 44, 34, 255))
    s.h(3, 10, 20, (72, 58, 44, 255))
    s.r(9, 5, 21, 13, SKIN)
    s.p(11, 8, OUT); s.p(15, 8, OUT)
    s.r(9, 13, 21, 13, SKIN_S)
    s.r(9, 5, 9, 13, SKIN_S)
    s.r(20, 5, 21, 6, (56, 44, 34, 255))
    # 肩章 / 挽袖
    s.r(8, 15, 9, 19, OCH2)
    s.r(21, 15, 22, 19, OCH2)
    s.r(8, 20, 9, 23, SKIN)
    s.r(21, 20, 22, 23, SKIN)
    s.r(8, 23, 22, 23, (110, 88, 54, 255))         # 腰带
    return finish(s, "m1")


def m2():
    """老汉：矮、驼背、花白发+白胡、手杖、长衫。"""
    ROBE, ROBE2 = (86, 82, 74, 255), (64, 60, 54, 255)
    s = person(24, 4, ROBE2, 16, 27, 6, ROBE, 8, 5, 8, cx=15, head_dx=-1)
    # 花白发
    s.r(8, 6, 20, 10, (168, 166, 158, 255))
    s.h(6, 11, 19, (150, 148, 140, 255))
    s.r(9, 9, 15, 15, SKIN)
    s.p(11, 11, OUT); s.p(14, 11, OUT)
    s.r(9, 15, 15, 15, (204, 202, 194, 255))       # 白胡
    s.r(9, 14, 10, 15, (214, 212, 204, 255))
    # 手杖（左手扶）
    s.r(6, 17, 6, 31, (98, 74, 54, 255))
    s.r(5, 16, 7, 16, (98, 74, 54, 255))
    return finish(s, "m2")


def w3():
    """老年妇：白发齐肩、灰开衫敞着露内衫、抱臂、最高最瘦。"""
    KD, KD2 = (112, 108, 100, 255), (88, 84, 78, 255)
    s = person(25, 4, (86, 82, 78, 255), 15, 24, 5, KD, 4, 4, 9, cx=15)
    # 白发（齐肩，包住两颊）
    s.r(9, 3, 21, 12, (226, 224, 214, 255))
    s.r(9, 3, 21, 3, (240, 238, 228, 255))
    s.r(10, 6, 16, 13, SKIN)
    s.p(12, 9, OUT); s.p(15, 9, OUT)
    s.r(10, 13, 16, 13, SKIN_S)
    s.r(17, 6, 21, 12, (196, 194, 184, 255))
    # 内衫 + 左右两片襟
    s.r(14, 15, 17, 24, (210, 202, 180, 255))
    s.r(9, 16, 11, 24, KD2)
    s.r(19, 16, 21, 24, KD2)
    # 抱臂
    s.r(10, 20, 21, 22, KD)
    s.r(13, 20, 18, 22, SKIN)
    s.r(13, 22, 18, 22, SKIN_S)
    return finish(s, "w3")


def m3():
    """老农：草帽（最宽轮廓）、墨绿短外套、卷裤脚。"""
    GR, GR2 = (78, 96, 66, 255), (56, 72, 50, 255)
    s = person(24, 5, (96, 92, 82, 255), 15, 23, 6, GR, 6, 5, 8, cx=15)
    # 草帽
    s.h(5, 5, 25, (200, 172, 110, 255))
    s.h(6, 5, 25, (162, 136, 80, 255))
    s.r(9, 2, 21, 5, (200, 172, 110, 255))
    s.h(2, 11, 19, (214, 186, 122, 255))
    s.r(8, 6, 22, 7, None)
    # 帽檐下的脸
    s.r(9, 7, 21, 13, SKIN)
    s.p(11, 9, OUT); s.p(15, 9, OUT)
    s.r(9, 13, 21, 13, SKIN_S)
    s.r(9, 7, 21, 7, (150, 128, 92, 255))          # 帽檐投影
    # 补丁 + 腰带
    s.r(10, 17, 12, 18, (58, 74, 52, 255))
    s.r(9, 23, 21, 23, (108, 86, 54, 255))
    # 卷裤脚
    s.r(9, 28, 12, 29, (152, 144, 126, 255))
    s.r(18, 28, 21, 29, (152, 144, 126, 255))
    return finish(s, "m3")


CHARS = {"w1": w1, "w2": w2, "m1": m1, "m2": m2, "w3": w3, "m3": m3}

if __name__ == "__main__":
    write = "--write" in sys.argv
    imgs = {}
    for k, fn in CHARS.items():
        im = fn()
        imgs[k] = im
        ys = [y for y in range(H) for x in range(W) if im.getpixel((x, y))[3] > 0]
        xs = [x for x in range(H * 0 + 0, 0)] or [x for y in range(H) for x in range(W) if im.getpixel((x, y))[3] > 0]
        print(f"{k}: h={max(ys)-min(ys)+1} w={max(xs)-min(xs)+1} "
              f"top={min(ys)} px={len(ys)}")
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
    sheet.convert("RGB").save("lab/_shots/_auth_v2.png")
    print("sheet -> lab/_shots/_auth_v2.png")