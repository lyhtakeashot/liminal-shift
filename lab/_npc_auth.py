# -*- coding: utf-8 -*-
"""NPC 逐格手绘：六个角色各自独立造型，不基于主角身体。
画布 32x32，脚底 y=31，默认朝左（引擎 facing=="right" 才翻转）。
用法：python lab/_npc_auth.py [--write] [--sheet]
"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image

W = H = 32

# ---- 调色板（土色系，与世界瓦片同族）----
OUT   = (26, 23, 20, 255)
SKIN  = (214, 172, 138, 255)
SKIN2 = (176, 132, 100, 255)
GREY  = (150, 148, 140, 255)   # 灰头巾 / 花白发
GREY2 = (116, 114, 108, 255)
NAVY  = (52, 66, 96, 255)      # 深蓝棉袄
NAVY2 = (36, 48, 72, 255)
INDIGO= (74, 68, 110, 255)     # 靛紫
INDIGO2=(54, 50, 84, 255)
OCHRE = (154, 128, 78, 255)    # 土黄褂
OCHRE2= (120, 98, 58, 255)
GREEN = (74, 92, 64, 255)      # 墨绿外套
GREEN2= (54, 70, 48, 255)
CREAM = (204, 196, 174, 255)   # 围裙 / 内衬
CREAM2= (170, 160, 138, 255)
STRAW = (198, 170, 108, 255)   # 草帽
STRAW2= (158, 132, 78, 255)
WHITE = (224, 222, 212, 255)   # 白发
BROWN = (96, 72, 52, 255)      # 棍 / 皮


class S:
    def __init__(self):
        self.d = {}

    def p(self, x, y, c):
        if 0 <= x < W and 0 <= y < H:
            self.d[(x, y)] = c

    def rect(self, x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.p(x, y, c)

    def ell(self, cx, cy, rx, ry, c):
        for y in range(cy - ry, cy + ry + 1):
            for x in range(cx - rx, cx + rx + 1):
                dx = (x - cx) / max(rx, .001)
                dy = (y - cy) / max(ry, .001)
                if dx * dx + dy * dy <= 1.02:
                    self.p(x, y, c)

    def img(self):
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        px = im.load()
        for (x, y), c in self.d.items():
            px[x, y] = c
        return outline(lit(im))


def lit(im):
    """全局顶光：越靠上越亮、越靠下越暗，给平涂块面做出体积。"""
    im = im.copy(); px = im.load()
    ys = [y for y in range(H) for x in range(W) if px[x, y][3] > 0]
    if not ys:
        return im
    top, bot = min(ys), max(ys)
    span = max(bot - top, 1)
    for y in range(top, bot + 1):
        f = 1.10 - 0.26 * ((y - top) / span)      # 1.10 → 0.84
        for x in range(W):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            px[x, y] = (max(0, min(255, int(r * f))), max(0, min(255, int(g * f))),
                        max(0, min(255, int(b * f))), a)
    return im


def outline(im):
    """沿 alpha 外轮廓补 1px 深色描边（与主角同风格）。"""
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


# ---------------- 六个人 ----------------

def w1():
    """老妇：灰头巾垂到肩、佝偻、双手交在身前、极宽裤腿。"""
    s = S()
    # 头巾（整块包住头，右侧垂布）
    s.ell(13, 8, 6, 6, GREY)
    s.rect(12, 3, 19, 12, GREY)
    s.rect(17, 12, 19, 16, GREY2)          # 垂布
    # 露出的脸（左前方，低头）
    s.rect(9, 7, 13, 12, SKIN)
    s.p(11, 10, OUT); s.p(13, 10, OUT)     # 眼
    s.rect(9, 12, 13, 12, SKIN2)           # 下巴阴影
    s.rect(8, 6, 10, 12, SKIN2)            # 侧脸阴影
    # 脖子
    s.rect(12, 13, 15, 13, SKIN2)
    # 棉袄（宽、驼背：整体前倾 1px）
    s.rect(8, 14, 19, 22, NAVY)
    s.rect(8, 14, 19, 14, NAVY2)
    s.rect(6, 15, 6, 21, NAVY2)            # 左臂（前侧）
    s.rect(21, 16, 21, 20, NAVY2)          # 右臂
    s.rect(12, 15, 15, 21, NAVY2)          # 门襟
    s.p(13, 17, CREAM2); s.p(14, 19, CREAM2)   # 盘扣
    # 双手交叠
    s.rect(11, 21, 17, 22, SKIN)
    s.rect(11, 22, 17, 22, SKIN2)
    # 宽裤
    s.rect(8, 23, 19, 29, NAVY2)
    s.rect(8, 23, 19, 23, NAVY)
    s.rect(13, 24, 14, 29, (24, 32, 50, 255))  # 裤缝
    s.rect(9, 30, 13, 31, OUT)             # 布鞋
    s.rect(16, 30, 20, 31, OUT)
    return s.img()


def w2():
    """中年妇：盘发髻、靛紫外衫、白围裙、窄身挺直。"""
    s = S()
    s.ell(14, 8, 5, 5, INDIGO2)            # 头发
    s.rect(9, 9, 18, 11, INDIGO2)
    s.ell(16, 4, 3, 2, INDIGO2)            # 发髻
    s.rect(10, 7, 15, 12, SKIN)            # 脸
    s.p(11, 9, OUT); s.p(14, 9, OUT)
    s.rect(10, 12, 15, 12, SKIN2)
    s.rect(16, 9, 18, 12, INDIGO2)         # 后脑发
    s.rect(12, 13, 15, 13, SKIN2)
    # 上衣
    s.rect(8, 14, 19, 21, INDIGO)
    s.rect(8, 14, 19, 14, INDIGO2)
    s.rect(7, 15, 7, 20, INDIGO2)
    s.rect(20, 15, 20, 20, INDIGO2)
    s.rect(13, 14, 14, 17, CREAM)          # 领口内衬
    # 围裙
    s.rect(10, 17, 17, 28, CREAM)
    s.rect(10, 17, 17, 17, CREAM2)
    s.rect(10, 22, 17, 22, CREAM2)
    s.rect(13, 18, 14, 27, CREAM2)         # 褶
    # 手（垂在身侧）
    s.rect(8, 20, 9, 22, SKIN)
    s.rect(18, 20, 19, 22, SKIN)
    # 裤脚 / 布鞋
    s.rect(9, 28, 12, 30, INDIGO2)
    s.rect(15, 28, 18, 30, INDIGO2)
    s.rect(9, 30, 12, 31, OUT)
    s.rect(15, 30, 18, 31, OUT)
    return s.img()


def m1():
    """壮年男：宽肩、短发、土黄褂、挽袖露前臂、体格最宽最壮。"""
    s = S()
    s.rect(9, 2, 18, 5, OUT)               # 短发
    s.rect(10, 3, 17, 5, (58, 46, 36, 255))
    s.rect(9, 5, 18, 12, SKIN)             # 脸
    s.p(11, 8, OUT); s.p(15, 8, OUT)
    s.rect(9, 11, 18, 12, SKIN2)
    s.rect(9, 5, 9, 12, SKIN2)             # 侧脸阴影
    s.rect(17, 5, 18, 6, (58, 46, 36, 255))# 鬓角
    s.rect(12, 13, 15, 13, SKIN2)
    # 肩（最宽的一处，横向 4..21）
    s.rect(5, 14, 21, 16, OCHRE)
    s.rect(4, 14, 21, 14, OCHRE2)          # 肩线
    s.rect(7, 17, 19, 23, OCHRE)
    s.rect(13, 15, 14, 23, OCHRE2)         # 门襟
    # 挽袖：上臂黄，前臂露肤
    s.rect(4, 15, 5, 19, OCHRE2)
    s.rect(20, 15, 21, 19, OCHRE2)
    s.rect(4, 20, 5, 23, SKIN)
    s.rect(20, 20, 21, 23, SKIN)
    # 腰带
    s.rect(7, 24, 19, 24, BROWN)
    s.p(12, 24, (128, 100, 68, 255))
    # 裤（直筒，比上身窄）
    s.rect(8, 25, 19, 29, (86, 82, 74, 255))
    s.rect(13, 25, 14, 29, (64, 60, 54, 255))
    # 布鞋
    s.rect(7, 30, 12, 31, OUT)
    s.rect(15, 30, 20, 31, OUT)
    return s.img()


def m2():
    """老汉：矮、驼背、花白短发+胡子、手杖、长衫。"""
    s = S()
    s.rect(9, 4, 18, 6, GREY2)             # 花白发
    s.rect(9, 7, 18, 13, SKIN)             # 脸（比别的角色低 2px）
    s.p(11, 9, OUT); s.p(15, 9, OUT)
    s.rect(9, 7, 9, 13, SKIN2)
    s.rect(9, 12, 18, 13, (196, 196, 188, 255))  # 白胡
    s.rect(9, 12, 11, 14, (206, 204, 196, 255))
    s.rect(12, 14, 15, 14, SKIN2)
    # 长衫（驼背：肩往前压，后背鼓）
    s.rect(7, 15, 19, 22, (84, 80, 72, 255))
    s.rect(7, 15, 19, 15, (66, 62, 56, 255))
    s.rect(8, 22, 19, 28, (84, 80, 72, 255))
    s.rect(13, 16, 14, 28, (66, 62, 56, 255))
    s.rect(7, 16, 7, 21, (66, 62, 56, 255))
    s.rect(19, 16, 19, 21, (66, 62, 56, 255))
    # 一手扶杖
    s.rect(18, 20, 19, 23, SKIN)
    # 手杖
    s.rect(5, 17, 5, 31, BROWN)
    s.rect(4, 16, 6, 16, BROWN)
    # 布鞋（从长衫下露出一点）
    s.rect(9, 29, 13, 31, OUT)
    s.rect(15, 29, 19, 31, OUT)
    return s.img()


def w3():
    """老年妇：白发齐肩、深灰开衫敞着露出内衫、抱臂站、个子最高。"""
    s = S()
    s.ell(14, 7, 6, 5, WHITE)              # 白发
    s.rect(8, 6, 19, 13, WHITE)
    s.rect(9, 8, 14, 13, SKIN)             # 脸
    s.p(10, 10, OUT); s.p(13, 10, OUT)
    s.rect(9, 13, 14, 13, SKIN2)
    s.rect(15, 6, 19, 13, (198, 196, 188, 255))  # 侧后白发阴影
    s.rect(12, 14, 15, 14, SKIN2)
    # 开衫（左右两片，中间露内衫）
    s.rect(7, 15, 19, 24, (110, 106, 98, 255))
    s.rect(7, 15, 19, 15, (90, 86, 80, 255))
    s.rect(12, 16, 15, 24, CREAM)          # 内衫
    s.rect(7, 16, 8, 23, (90, 86, 80, 255))  # 左襟
    s.rect(18, 16, 19, 23, (90, 86, 80, 255))# 右襟
    # 抱臂
    s.rect(8, 19, 18, 21, (110, 106, 98, 255))
    s.rect(11, 19, 15, 21, SKIN)           # 交叠的手
    s.rect(11, 21, 15, 21, SKIN2)
    # 裙 / 裤
    s.rect(8, 25, 19, 29, (88, 84, 78, 255))
    s.rect(13, 25, 14, 29, (70, 66, 62, 255))
    s.rect(9, 30, 13, 31, OUT)
    s.rect(15, 30, 19, 31, OUT)
    return s.img()


def m3():
    """老农：草帽（本轮最宽的轮廓）、墨绿短外套、卷裤脚。"""
    s = S()
    # 草帽：帽檐极宽 + 帽顶
    s.ell(15, 6, 9, 2, STRAW)
    s.rect(6, 6, 23, 6, STRAW2)
    s.ell(15, 4, 4, 3, STRAW)
    s.rect(11, 1, 18, 4, STRAW)
    s.rect(11, 1, 18, 1, STRAW2)
    # 脸（帽檐下半张脸）
    s.rect(10, 7, 18, 13, SKIN)
    s.p(12, 10, OUT); s.p(16, 10, OUT)
    s.rect(10, 12, 18, 13, SKIN2)
    s.rect(10, 7, 10, 13, SKIN2)
    s.rect(12, 6, 17, 6, (140, 132, 110, 255))  # 帽檐投影在额头
    s.rect(12, 14, 15, 14, SKIN2)
    # 墨绿短外套
    s.rect(7, 15, 19, 23, GREEN)
    s.rect(7, 15, 19, 15, GREEN2)
    s.rect(13, 16, 14, 23, GREEN2)
    s.rect(5, 16, 5, 22, GREEN2)
    s.rect(21, 16, 21, 22, GREEN2)
    s.rect(7, 23, 19, 23, BROWN)           # 腰带
    s.rect(10, 16, 11, 18, (58, 74, 52, 255))   # 补丁
    # 手
    s.rect(5, 21, 6, 23, SKIN)
    s.rect(20, 21, 21, 23, SKIN)
    # 卷裤脚
    s.rect(8, 24, 19, 27, (96, 92, 82, 255))
    s.rect(13, 24, 14, 29, (70, 66, 58, 255))
    s.rect(8, 28, 12, 29, (150, 142, 124, 255))
    s.rect(15, 28, 19, 29, (150, 142, 124, 255))
    s.rect(9, 30, 13, 31, (70, 52, 40, 255))
    s.rect(15, 30, 19, 31, (70, 52, 40, 255))
    return s.img()


CHARS = {"w1": w1, "w2": w2, "m1": m1, "m2": m2, "w3": w3, "m3": m3}

if __name__ == "__main__":
    write = "--write" in sys.argv
    os.makedirs("lab/_shots", exist_ok=True)
    imgs = {}
    for k, fn in CHARS.items():
        im = fn()
        imgs[k] = im
        n = sum(1 for y in range(H) for x in range(W) if im.getpixel((x, y))[3] > 0)
        top = min((y for y in range(H) for x in range(W) if im.getpixel((x, y))[3] > 0), default=-1)
        wid = len({x for y in range(H) for x in range(W) if im.getpixel((x, y))[3] > 0})
        print(f"{k}: opaque={n} top_y={top} cols={wid}")
        if write:
            im.save(f"assets/npc/{k}.png")

    # 对照图：主角 + 六人，8 倍
    hero = Image.open("美术资产/主角/Sprite-主角-Sheet.png").convert("RGBA")
    hf = hero.crop((9 * 32, 0, 10 * 32, 32)).transpose(Image.FLIP_LEFT_RIGHT)
    order = ["hero", "w1", "w2", "m1", "m2", "w3", "m3"]
    Z = 8
    sheet = Image.new("RGBA", (32 * Z * len(order) + 8 * (len(order) - 1), 32 * Z), (58, 62, 50, 255))
    for i, k in enumerate(order):
        im = hf if k == "hero" else imgs[k]
        sheet.alpha_composite(im.resize((32 * Z, 32 * Z), Image.NEAREST), (i * (32 * Z + 8), 0))
    sheet.convert("RGB").save("lab/_shots/_auth_v1.png")
    print("sheet -> lab/_shots/_auth_v1.png")