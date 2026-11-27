# -*- coding: utf-8 -*-
"""NPC v6：以主角帧为身体底（保留画师的脸与明暗），只换头部造型/道具/衣色。
关键：不是"改颜色"，是改写剪影——头巾、草帽、白发、胡子、手杖、围裙。
"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image

W = H = 32
HERO = "美术资产/主角/Sprite-主角-Sheet.png"
FRAME = 9          # 侧身朝右，载入后镜像成朝左

# 主角调色板（按亮度分组，用来保持明暗关系）
HERO_TONES = {
    "hair": [(47, 38, 26), (88, 69, 47), (106, 76, 54), (132, 112, 86), (167, 145, 120)],
    "skin": [(158, 112, 99), (225, 162, 143), (238, 193, 156), (242, 227, 201)],
    "coat": [(61, 61, 60), (74, 74, 74), (100, 100, 99), (125, 125, 124), (149, 149, 148), (197,197,194)],
    "gold": [(176, 134, 24), (205, 160, 76), (236, 220, 128)],
    "dark": [(10, 17, 9), (26, 26, 24), (44, 44, 42)],
}


def load_hero():
    im = Image.open(HERO).convert("RGBA")
    f = im.crop((FRAME * 32, 0, FRAME * 32 + 32, 32)).transpose(Image.FLIP_LEFT_RIGHT)
    return f


def lum(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


def tint(c, target_hi, target_lo, src_hi=150.0, src_lo=55.0):
    """按亮度在 target_lo..target_hi 之间插值，保留原图的明暗层次。"""
    l = lum(c)
    k = (l - src_lo) / max(1.0, src_hi - src_lo)
    k = max(0.0, min(1.0, k))
    return (int(target_lo[0] + (target_hi[0] - target_lo[0]) * k),
            int(target_lo[1] + (target_hi[1] - target_lo[1]) * k),
            int(target_lo[2] + (target_hi[2] - target_lo[2]) * k), 255)


def is_grey(c):
    r, g, b = c[0], c[1], c[2]
    return abs(r - g) <= 6 and abs(g - b) <= 8 and 40 <= lum(c) <= 210


def is_skin(c):
    return c[0] > 140 and c[0] - c[2] > 30 and c[1] > 90


def is_hair(c):
    return 40 <= lum(c) <= 190 and c[0] > c[2] + 10 and c[1] < c[0]


def cloth_tint(im, rows, hi, lo):
    px = im.load()
    for y in rows:
        for x in range(W):
            c = px[x, y]
            if c[3] == 0 or is_skin(c) or lum(c) < 50:
                continue
            px[x, y] = tint(c, hi, lo)


def erase(im, x0, y0, x1, y1):
    px = im.load()
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            px[x, y] = (0, 0, 0, 0)


def put(im, x, y, c):
    if 0 <= x < W and 0 <= y < H:
        im.putpixel((x, y), (c[0], c[1], c[2], 255))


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
                    dst[nx, ny] = (10, 17, 9, 255)
    return out


# ---------- 头部/道具绘制 ----------
HAIR_COLS = {(47, 38, 26), (72, 53, 27), (88, 69, 47), (106, 76, 54),
             (132, 112, 86), (167, 145, 120), (193, 177, 143)}


def tint_hair(im, ramp):
    """只把"头发像素"按亮度映射到新材质的四阶，形状和阴影全保留。"""
    px = im.load()
    hs = [(x, y) for y in range(0, 9) for x in range(W)
          if px[x, y][3] > 0 and px[x, y][:3] in HAIR_COLS]
    if not hs:
        return
    ls = sorted(lum(px[x, y]) for x, y in hs)
    lo, hi = ls[len(ls) // 10], ls[-max(1, len(ls) // 10)]
    for x, y in hs:
        l = lum(px[x, y])
        k = (l - lo) / max(1.0, hi - lo)
        k = max(0.0, min(1.0, k))
        pos = k * (len(ramp) - 1)
        i0 = int(pos); i1 = min(i0 + 1, len(ramp) - 1)
        f = pos - i0
        a, b = ramp[i0], ramp[i1]
        put(im, x, y, (int(a[0] + (b[0] - a[0]) * f),
                       int(a[1] + (b[1] - a[1]) * f),
                       int(a[2] + (b[2] - a[2]) * f)))


def headscarf(im):
    """灰头巾：头发换灰布 + 顶部一道折痕 + 后脑垂布到肩。"""
    tint_hair(im, [(96, 94, 88), (128, 126, 119), (158, 156, 148), (188, 186, 178)])
    px = im.load()
    for x in range(12, 20):
        if px[x, 2][3] > 0:
            put(im, x, 2, (96, 94, 88))
    for y in range(0, 4):
        for x in range(10, 22):
            if px[x, y][3] > 0:
                put(im, x, y, (150, 148, 140))
    for y in range(5, 17):
        put(im, 21, y, (128, 126, 119))
        put(im, 22, y, (104, 102, 96))
    for x in range(19, 23):
        put(im, x, 16, (96, 94, 88))
    for y in range(0, 3):
        for x in range(11, 21):
            c = px[x, 3]
            if c[3] > 0:
                put(im, x, y, (150, 148, 140) if y == 0 else (128, 126, 119))


def strawhat(im):
    """草帽：头发换草色 + 宽帽檐。"""
    tint_hair(im, [(150, 126, 78), (176, 150, 96), (206, 180, 126), (228, 204, 152)])
    px = im.load()
    for x in range(4, 28):
        put(im, x, 5, (192, 166, 112))
    for x in range(5, 27):
        put(im, x, 6, (150, 126, 78))
    for x in range(7, 25):
        put(im, x, 4, (222, 198, 146))
    for x in range(12, 21):
        put(im, x, 4, (120, 96, 60))       # 帽带
    for x in range(10, 22):
        if px[x, 3][3] > 0:
            put(im, x, 3, (206, 180, 126))


def whitehair(im):
    """白发。"""
    tint_hair(im, [(150, 150, 148), (182, 182, 178), (212, 212, 206), (242, 242, 234)])


def bun(im):
    """黑发 + 盘髻。"""
    tint_hair(im, [(28, 24, 28), (44, 38, 42), (64, 56, 60), (88, 78, 82)])
    for y in range(0, 3):
        for x in range(17, 22):
            put(im, x, y, (44, 38, 42))
    put(im, 18, 0, (64, 56, 60)); put(im, 19, 0, (64, 56, 60))


def cropped(im):
    """短寸头：深棕。"""
    tint_hair(im, [(32, 26, 20), (50, 40, 30), (72, 58, 44), (98, 80, 60)])


def beard(im):
    """白胡（画在下巴一带）。"""
    px = im.load()
    for y in range(11, 15):
        for x in range(10, 17):
            c = px[x, y]
            if c[3] == 0:
                continue
            if is_skin(c):
                put(im, x, y, (214, 212, 204) if y < 13 else (186, 184, 176))


def cane(im):
    """手杖。"""
    for y in range(16, 32):
        put(im, 6, y, (100, 76, 56))
        put(im, 7, y, (72, 54, 38))
    for x in range(5, 8):
        put(im, x, 15, (120, 94, 68))


def apron(im):
    """白围裙：盖住躯干下半 + 腿的上半。"""
    hi, mid, lo = (242, 227, 201), (213, 200, 170), (186, 172, 142)
    left = [None] * 32
    px = im.load()
    for y in range(16, 30):
        xs = [x for x in range(9, 24) if px[x, y][3] > 0]
        if not xs:
            continue
        x0, x1 = min(xs) + 2, max(xs) - 1
        for x in range(x0, x1 + 1):
            put(im, x, y, mid)
        put(im, x0, y, hi)
        put(im, x1, y, lo)
    for x in range(13, 17):
        put(im, x, 16, hi)


# ---------- 六个角色 ----------
def w1():
    im = load_hero()
    cloth_tint(im, range(13, 25), (92, 104, 130), (36, 43, 60))     # 深蓝棉袄
    cloth_tint(im, range(25, 30), (70, 82, 108), (36, 43, 60))      # 同色宽裤
    headscarf(im)
    return outline(im)


def w2():
    im = load_hero()
    cloth_tint(im, range(13, 25), (108, 100, 148), (48, 42, 74))
    bun(im)
    apron(im)
    return outline(im)


def m1():
    im = load_hero()
    cloth_tint(im, range(13, 25), (182, 158, 110), (96, 78, 46))
    cropped(im)
    return outline(im)


def m2():
    im = load_hero()
    cloth_tint(im, range(13, 30), (155, 155, 152), (61, 61, 60))
    whitehair(im)
    beard(im)
    cane(im)
    return outline(im)


def w3():
    im = load_hero()
    cloth_tint(im, range(13, 25), (128, 142, 134), (46, 58, 54))
    cloth_tint(im, range(25, 30), (96, 108, 102), (40, 50, 46))
    whitehair(im)
    return outline(im)


def m3():
    im = load_hero()
    cloth_tint(im, range(13, 25), (106, 124, 94), (46, 60, 44))
    strawhat(im)
    return outline(im)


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
    for k, fn in CHARS.items():
        im = fn()
        imgs[k] = im
        n, c, e = metrics(im)
        print(f"{k}: px={n} colors={c} edges={e}")
        if write:
            im.save(f"assets/npc/{k}.png")
    hero = load_hero()
    order = ["hero", "w1", "w2", "m1", "m2", "w3", "m3"]
    Z = 8
    sheet = Image.new("RGBA", (32 * Z * len(order) + 8 * (len(order) - 1), 32 * Z), (58, 62, 50, 255))
    for i, k in enumerate(order):
        im = hero if k == "hero" else imgs[k]
        sheet.alpha_composite(im.resize((32 * Z, 32 * Z), Image.NEAREST), (i * (32 * Z + 8), 0))
    sheet.convert("RGB").save("lab/_shots/_auth_v6.png")
    print("sheet -> lab/_shots/_auth_v6.png")