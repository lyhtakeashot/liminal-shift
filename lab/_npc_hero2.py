# -*- coding: utf-8 -*-
"""按用户指示：**以主角帧为身体基底**做 NPC，但改服饰 / 发色 / 性别 / 体形 / 瞳色。

流程（每张，在 32×32 原画帧上做，最后 ×2 → 32×64，与主角粒度一致）：
  1. 纵向缩放（矮一点/高一点）+ 逐行横向变形（肩宽/腰身）→ 体形与性别
  2. 驼背：上半身逐行前移
  3. 衣服按亮度重映射（保留原画明暗层次）→ 服饰
  4. 头发按亮度重映射 → 发色；头顶加头巾/草帽/盘髻/白发
  5. 眼睛两色替换 → 瞳色
  6. 道具：手杖/围裙/白胡
  7. 镜像成默认朝左（引擎约定 facing=="right" 才翻转），×2 放大

主角原图：美术资产/主角/Sprite-主角-Sheet.png 第 9 帧（侧身）。
用法：python lab/_npc_hero2.py [--write]
"""
import sys
from PIL import Image

SHEET = "美术资产/主角/Sprite-主角-Sheet.png"
FRAME = 9
S = 32
OUT = 64

HAIR = [(47, 38, 26), (72, 53, 27), (88, 69, 47), (106, 76, 54),
        (132, 112, 86), (167, 145, 120), (193, 177, 143)]
CLOTH = [(61, 61, 60), (74, 74, 74), (100, 100, 99), (125, 125, 124),
         (149, 149, 148), (197, 197, 194)]
SHIRT = [(213, 200, 170), (236, 236, 227), (242, 227, 201)]
SKIN = [(238, 193, 156), (225, 162, 143), (158, 112, 99), (170, 102, 93)]
SKIN_HI = [(213, 200, 170), (236, 236, 227), (242, 227, 201)]   # 脸部高光（原画 W 区）
SKIN_HI_RAMP = [(213, 200, 170), (236, 236, 227), (242, 227, 201)]
GOLD = [(176, 134, 24), (205, 160, 76), (236, 220, 128)]
EYE_D = (94, 26, 52)
EYE_L = (198, 125, 156)


def lum(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


def load():
    im = Image.open(SHEET).convert("RGBA")
    return im.crop((FRAME * S, 0, (FRAME + 1) * S, S))


def vscale(im, k):
    h = max(1, int(round(S * k)))
    r = im.resize((S, h), Image.NEAREST)
    out = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    out.alpha_composite(r, (0, S - h))          # 脚底对齐，往上长
    return out


def hwarp(im, prof, hunch=0.0):
    """逐行横向缩放 + 前移。prof(y) -> 横向系数；hunch>0 时上半身向 +x 倾斜。"""
    src = im.load()
    out = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    dst = out.load()
    for y in range(S):
        xs = [x for x in range(S) if src[x, y][3] > 0]
        if not xs:
            continue
        x0, x1 = min(xs), max(xs)
        w = x1 - x0 + 1
        k = prof(y)
        nw = max(1, int(round(w * k)))
        if nw > 16:            # 内容不许超过 16 宽：最后要 ×2 塞进 32，超了就得压，压了必花
            nw = 16
        cx = (x0 + x1) / 2.0
        if hunch and y < 16:
            t = (16 - y) / 16.0
            cx += hunch * t
        left = int(round(cx - nw / 2.0))
        for i in range(nw):
            sx = x0 + int(i * w / nw)
            dx = left + i
            if 0 <= dx < S:
                dst[dx, y] = src[sx, y]
    return out


def remap(im, cols, ramp):
    """把 cols 里的颜色按亮度映射到 ramp（保留明暗阶数与形状）。"""
    p = im.load()
    for y in range(S):
        for x in range(S):
            r, g, b, a = p[x, y]
            if a == 0 or (r, g, b) not in cols:
                continue
            ls = sorted(lum(c) for c in cols)
            lo, hi = ls[0], ls[-1]
            f = (lum((r, g, b)) - lo) / max(1.0, hi - lo)
            pos = f * (len(ramp) - 1)
            i0 = int(pos)
            i1 = min(i0 + 1, len(ramp) - 1)
            t = pos - i0
            a0, a1 = ramp[i0], ramp[i1]
            p[x, y] = (int(a0[0] + (a1[0] - a0[0]) * t),
                       int(a0[1] + (a1[1] - a0[1]) * t),
                       int(a0[2] + (a1[2] - a0[2]) * t), 255)


def put(im, x, y, c):
    p = im.load()
    if 0 <= x < S and 0 <= y < S:
        p[x, y] = (c[0], c[1], c[2], 255)


def get(im, x, y):
    return im.load()[x, y]


def flat(im, x0, y0, x1, y1, c):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            put(im, x, y, c)


# ---------------------------------------------------------------- 道具/头饰
def headscarf(im, ramp):
    """灰头巾：把头发区换成布，加高光折痕 + 脑后结与垂布。"""
    p = im.load()
    hs = [(x, y) for y in range(0, 14) for x in range(S) if p[x, y][:3] in HAIR]
    for x, y in hs:
        l = lum(p[x, y])
        put(im, x, y, ramp[0] if l < 90 else (ramp[1] if l < 140 else ramp[2]))
    for x in range(11, 22):                       # 顶面高光
        if get(im, x, 2)[3] > 0:
            put(im, x, 2, ramp[2])
    for x in range(9, 13):                        # 脑后结
        put(im, x, 4, ramp[1])
        put(im, x, 5, ramp[0])
    for y in range(6, 18):                        # 垂布（越往下越暗）
        put(im, 8, y, ramp[1] if y < 11 else ramp[0])
        put(im, 9, y, ramp[0] if y < 12 else ramp[1])
        if y < 10:
            put(im, 7, y, ramp[0])


def strawhat(im, hair_ramp):
    remap(im, set(HAIR), hair_ramp)
    for x in range(5, 28):                        # 帽檐两行
        put(im, x, 5, (208, 180, 124))
        put(im, x, 6, (168, 142, 92))
    for x in range(6, 27):
        put(im, x, 4, (222, 198, 146))
    for y in range(0, 4):                         # 帽冠
        for x in range(11, 22):
            put(im, x, y, (196, 170, 114) if y < 3 else (168, 142, 92))
    for x in range(12, 21):                       # 帽带
        put(im, x, 3, (110, 88, 54))


def bun(im, ramp):
    remap(im, set(HAIR), ramp)
    for y in range(0, 3):
        for x in range(18, 23):
            put(im, x, y, ramp[1])
    put(im, 18, 0, ramp[2])
    put(im, 19, 0, ramp[2])


def beard(im, ramp):
    """白胡：只盖下半张脸，别糊住眼睛。"""
    for y in range(12, 16):                       # 下巴
        for x in range(13, 21):
            if get(im, x, y)[3] > 0:
                put(im, x, y, ramp[1] if y < 14 else ramp[0])
    for y in range(10, 13):                       # 两鬓 + 上唇
        for x in (12, 13, 20, 21):
            if get(im, x, y)[3] > 0:
                put(im, x, y, ramp[2])
    for x in range(14, 20):
        put(im, x, 11, ramp[2])
    for x in range(15, 20):                       # 胡尖
        put(im, x, 16, ramp[1])
        put(im, x, 17, ramp[0])


def apron(im, ramp):
    for y in range(18, 26):
        for x in range(13, 18):
            if get(im, x, y)[3] > 0:
                put(im, x, y, ramp[1] if x < 17 else ramp[0])
    for x in range(12, 18):
        put(im, x, 17, ramp[2])


def cane(im):
    for y in range(12, 32):
        put(im, 23, y, (124, 94, 60))
    put(im, 22, 11, (148, 114, 76))
    put(im, 22, 12, (148, 114, 76))


def eyes(im, dark, light):
    p = im.load()
    for y in range(S):
        for x in range(S):
            r, g, b, a = p[x, y]
            if a == 0:
                continue
            if (r, g, b) == EYE_D:
                p[x, y] = (dark[0], dark[1], dark[2], 255)
            elif (r, g, b) == EYE_L:
                p[x, y] = (light[0], light[1], light[2], 255)


# ---------------------------------------------------------------- 六人设定
CHAR = {
    # 宽肩壮汉：肩 ×1.14、腰 ×1.08
    "m1": dict(prof=lambda y: 1.14 if y < 18 else (1.08 if y < 26 else 1.0),
               hunch=0.0, vs=1.0,
               hair=[(30, 24, 18), (48, 38, 26), (68, 54, 38), (92, 74, 54)],
               cloth=[(46, 36, 20), (78, 62, 34), (114, 92, 52), (152, 126, 78)],
               shirt=[(150, 140, 110), (186, 176, 146), (206, 196, 166)],
               gold=[(120, 96, 40), (150, 120, 52), (180, 150, 70)],
               eye=((42, 32, 26), (120, 104, 88)), prop=None),
    # 农妇：肩窄、头巾、深蓝棉袄
    "w1": dict(prof=lambda y: 0.94 if y < 18 else (0.96 if y < 26 else 1.0),
               hunch=0.0, vs=0.98,
               hair=[(150, 150, 146), (176, 176, 172), (200, 200, 196), (218, 218, 214)],
               cloth=[(38, 50, 76), (56, 72, 102), (78, 96, 128), (100, 120, 152)],
               shirt=[(150, 150, 140), (186, 186, 176), (206, 206, 196)],
               gold=[(96, 88, 70), (126, 116, 94), (156, 146, 120)],
               eye=((52, 38, 32), (168, 138, 118)), prop="scarf"),
    # 年轻媳妇：最瘦、盘髻、白围裙
    "w2": dict(prof=lambda y: 0.90 if y < 18 else (0.88 if y < 26 else 0.96),
               hunch=0.0, vs=1.0,
               hair=[(28, 22, 26), (46, 38, 42), (66, 56, 60), (88, 76, 80)],
               cloth=[(56, 52, 84), (80, 74, 114), (104, 98, 140), (128, 122, 164)],
               shirt=[(160, 158, 150), (198, 196, 188), (218, 216, 208)],
               gold=[(110, 100, 86), (140, 128, 110), (170, 158, 136)],
               eye=((34, 26, 30), (120, 96, 110)), prop="bun+apron"),
    # 老汉：驼背、白发白胡、灰长衫、手杖
    "m2": dict(prof=lambda y: 0.96 if y < 26 else 1.02,
               hunch=1.6, vs=0.95,
               hair=[(112, 110, 104), (140, 138, 132), (168, 166, 160), (194, 192, 186)],
               cloth=[(52, 52, 52), (72, 72, 70), (94, 94, 90), (116, 116, 112)],
               shirt=[(150, 148, 140), (184, 182, 174), (206, 204, 196)],
               gold=[(110, 106, 98), (140, 136, 126), (170, 166, 154)],
               eye=((70, 74, 78), (150, 158, 164)), prop="beard+cane"),
    # 老妇：矮、微驼、白发、深青灰开衫
    "w3": dict(prof=lambda y: 0.92 if y < 18 else (0.94 if y < 26 else 0.98),
               hunch=1.0, vs=0.95,
               hair=[(128, 126, 120), (156, 154, 148), (184, 182, 176), (208, 206, 200)],
               cloth=[(46, 64, 60), (68, 90, 84), (92, 116, 110), (116, 140, 132)],
               shirt=[(140, 138, 130), (174, 172, 164), (198, 196, 188)],
               gold=[(96, 96, 84), (126, 126, 112), (156, 156, 140)],
               eye=((60, 48, 40), (150, 130, 112)), prop=None),
    # 矮壮老汉：草帽、墨绿短褂
    "m3": dict(prof=lambda y: 1.06 if y < 18 else (1.04 if y < 26 else 1.0),
               hunch=0.3, vs=0.97,
               hair=[(112, 110, 104), (144, 142, 136), (172, 170, 164), (196, 194, 188)],
               cloth=[(42, 62, 44), (64, 88, 66), (88, 114, 88), (112, 138, 110)],
               shirt=[(146, 144, 130), (180, 178, 164), (202, 200, 186)],
               gold=[(100, 98, 78), (130, 128, 104), (160, 158, 130)],
               eye=((40, 36, 32), (110, 104, 96)), prop="straw"),
}


def masks(im):
    """从**原画**取两张掩码：头发区、皮肤区（供后面补脸周描边用）。"""
    p = im.load()
    ha, sk = set(), set()
    for y in range(S):
        for x in range(S):
            r, g, b, a = p[x, y]
            if a == 0:
                continue
            t = (r, g, b)
            if t in HAIR:
                ha.add((x, y))
            elif t in SKIN or t in SKIN_HI:
                sk.add((x, y))
    return ha, sk


def readback(im, hair_mask, skin_mask):
    """头发挨着皮肤的那一圈压暗 + 整体轮廓压暗 —— 浅发色老人全靠这一圈才认得出脸。"""
    p = im.load()
    for (x, y) in hair_mask:
        near = any((x + dx, y + dy) in skin_mask
                   for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        if near:
            r, g, b, a = p[x, y]
            p[x, y] = (int(r * 0.55), int(g * 0.55), int(b * 0.55), a)
    edge = []
    for y in range(S):
        for x in range(S):
            if p[x, y][3] == 0:
                continue
            if any(not (0 <= x + dx < S and 0 <= y + dy < S) or p[x + dx, y + dy][3] == 0
                   for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                edge.append((x, y))
    for x, y in edge:
        r, g, b, a = p[x, y]
        p[x, y] = (int(r * 0.78), int(g * 0.78), int(b * 0.78), a)


def build(cid):
    s = CHAR[cid]
    im = load()
    ha_mask, sk_mask = masks(im)
    if s["vs"] != 1.0:
        im = vscale(im, s["vs"])
    im = hwarp(im, s["prof"], s["hunch"])
    remap(im, set(CLOTH), s["cloth"])
    remap(im, set(GOLD), s["gold"])
    # 注意：SHIRT 那三色其实是**脸部高光**（y6..12 的 W 区），不能当衣料重映射，
    # 否则整张脸会被染成外套色 —— 这是第一版翻车的原因。
    remap(im, set(SKIN_HI), s.get("skin", SKIN_HI_RAMP))
    prop = s["prop"] or ""
    if "scarf" in prop:
        headscarf(im, s["hair"])
    elif "straw" in prop:
        strawhat(im, s["hair"])
    elif "bun" in prop:
        bun(im, s["hair"])
    else:
        remap(im, set(HAIR), s["hair"])
    if "beard" in prop:
        beard(im, s["hair"])
    if "cane" in prop:
        cane(im)
    if "apron" in prop:
        apron(im, [(150, 148, 140), (188, 186, 178), (210, 208, 200)])
    eyes(im, s["eye"][0], s["eye"][1])
    readback(im, ha_mask, sk_mask)
    im = im.transpose(Image.FLIP_LEFT_RIGHT)      # 默认朝左
    bb = im.getbbox()
    im = im.crop(bb)
    k = min(2.0, 32.0 / im.width)                 # 内容超过 16 宽就压一点，别裁掉手脚
    im = im.resize((max(1, int(round(im.width * k))),
                    max(1, int(round(im.height * k)))), Image.NEAREST)
    out = Image.new("RGBA", (32, OUT), (0, 0, 0, 0))
    out.alpha_composite(im, ((32 - im.width) // 2, OUT - im.height))
    return out


def main():
    write = "--write" in sys.argv
    tiles = [build(cid) for cid in CHAR]
    if write:
        for cid, t in zip(CHAR, tiles):
            t.save(f"assets/npc/{cid}.png")
    hero = Image.open("美术资产/主角/Sprite-主角-Sheet-64.png").convert("RGBA")
    sheet = Image.new("RGBA", (40 + len(tiles) * 40, 80), (46, 44, 40, 255))
    sheet.alpha_composite(hero.crop((0, 0, 32, OUT)), (4, 8))
    for i, t in enumerate(tiles):
        sheet.alpha_composite(t, (44 + i * 40, 8))
    sheet.resize((sheet.width * 5, sheet.height * 5), Image.NEAREST).save("lab/_shots/_hero2_sheet.png")
    print("ok", "written" if write else "preview")


if __name__ == "__main__":
    main()