# -*- coding: utf-8 -*-
"""NPC 分年代独立贴图：`assets/npc/<id>_<frame>.png` × 12（任务书 docs/PROMPT-npc-era-exec.md）。

由 `lab/_npc_hero2.py` 改：管线一行没换（主角侧身帧 → 体形 → 衣色/发色/瞳色 → 头巾/草帽/白胡/
围裙/手杖 → 镜像朝左 → ×2 成 32×64），只把「六人固定一组参数」拆成「(id, frame) → 一组参数」，
配色按任务书 §3 的色板表；体形（prof/hunch/vs）沿用现有六人一人一套，不动。

用法：
  python lab/_npc_era.py            # 只出预览拼图 lab/_shots/npc_era_12x.png
  python lab/_npc_era.py --write    # 落盘 12 张 assets/npc/<id>_<frame>.png
  python lab/_npc_era.py --stat     # 打印落盘后的实测（不透明像素/平均饱和/平均明度/主色）
"""
import sys
from PIL import Image, ImageDraw, ImageFont

SHEET = "美术资产/主角/Sprite-主角-Sheet.png"
HERO64 = "美术资产/主角/Sprite-主角-Sheet-64.png"
FRAME = 9
S = 32
OUT = 64
SHOT = "lab/_shots/npc_era_12x.png"

# 原画的四组基准色（重映射的**来源**色号，与 _npc_hero2.py 相同）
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


def mix(a, b, t):
    return (int(a[0] + (b[0] - a[0]) * t),
            int(a[1] + (b[1] - a[1]) * t),
            int(a[2] + (b[2] - a[2]) * t))


def ramp(*cols, n=4):
    """把 2~4 色的「暗→亮」色板插值成 n 阶，remap 出来的明暗层次才够。"""
    if len(cols) >= n:
        return list(cols)
    out = []
    for i in range(n):
        p = i * (len(cols) - 1) / float(n - 1)
        i0 = int(p)
        i1 = min(i0 + 1, len(cols) - 1)
        out.append(mix(cols[i0], cols[i1], p - i0))
    return out


def desat(cols, k=0.88):
    """把一档色板的 HSV 饱和度按 k 收一点（色相不动）。门禁 E4 与 §3 色板打架时用。"""
    import colorsys
    out = []
    for c in cols:
        h, s, v = colorsys.rgb_to_hsv(c[0] / 255.0, c[1] / 255.0, c[2] / 255.0)
        r, g, b = colorsys.hsv_to_rgb(h, s * k, v)
        out.append((int(round(r * 255)), int(round(g * 255)), int(round(b * 255))))
    return out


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


def remap(im, cols, rp, ymin=0):
    """把 cols 里的颜色按亮度映射到 rp（保留明暗阶数与形状）。"""
    p = im.load()
    if not rp:
        return
    ls = sorted(lum(c) for c in cols)
    lo, hi = ls[0], ls[-1]
    for y in range(ymin, S):
        for x in range(S):
            r, g, b, a = p[x, y]
            if a == 0 or (r, g, b) not in cols:
                continue
            f = (lum((r, g, b)) - lo) / max(1.0, hi - lo)
            pos = f * (len(rp) - 1)
            i0 = int(pos)
            i1 = min(i0 + 1, len(rp) - 1)
            t = pos - i0
            p[x, y] = (int(rp[i0][0] + (rp[i1][0] - rp[i0][0]) * t),
                       int(rp[i0][1] + (rp[i1][1] - rp[i0][1]) * t),
                       int(rp[i0][2] + (rp[i1][2] - rp[i0][2]) * t), 255)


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


# ---------------------------------------------------------------- 道具 / 头饰
def headscarf(im, rp):
    """灰头巾：把头发区换成布，加高光折痕 + 脑后结与垂布。"""
    p = im.load()
    hs = [(x, y) for y in range(0, 14) for x in range(S) if p[x, y][:3] in HAIR]
    for x, y in hs:
        l = lum(p[x, y])
        put(im, x, y, rp[0] if l < 90 else (rp[1] if l < 140 else rp[2]))
    for x in range(11, 22):                       # 顶面高光
        if get(im, x, 2)[3] > 0:
            put(im, x, 2, rp[2])
    for x in range(9, 13):                        # 脑后结
        put(im, x, 4, rp[1])
        put(im, x, 5, rp[0])
    for y in range(6, 18):                        # 垂布（越往下越暗）
        put(im, 8, y, rp[1] if y < 11 else rp[0])
        put(im, 9, y, rp[0] if y < 12 else rp[1])
        if y < 10:
            put(im, 7, y, rp[0])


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


def bun(im, rp):
    remap(im, set(HAIR), rp)
    for y in range(0, 3):
        for x in range(18, 23):
            put(im, x, y, rp[1])
    put(im, 18, 0, rp[2])
    put(im, 19, 0, rp[2])


def beard(im, rp):
    """白胡：只盖下半张脸，别糊住眼睛。"""
    for y in range(12, 16):                       # 下巴
        for x in range(13, 21):
            if get(im, x, y)[3] > 0:
                put(im, x, y, rp[1] if y < 14 else rp[0])
    for y in range(10, 13):                       # 两鬓 + 上唇
        for x in (12, 13, 20, 21):
            if get(im, x, y)[3] > 0:
                put(im, x, y, rp[2])
    for x in range(14, 20):
        put(im, x, 11, rp[2])
    for x in range(15, 20):                       # 胡尖
        put(im, x, 16, rp[1])
        put(im, x, 17, rp[0])


def apron(im, rp):
    for y in range(18, 26):
        for x in range(13, 18):
            if get(im, x, y)[3] > 0:
                put(im, x, y, rp[1] if x < 17 else rp[0])
    for x in range(12, 18):
        put(im, x, 17, rp[2])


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


# ---------------------------------------------------------------- 年代细节
def trouser(im, rp, y0=25):
    """下半身（y>=y0）的布料压成裤子色：整条腿一种深色，和上装分开。"""
    p = im.load()
    for y in range(y0, S):
        for x in range(S):
            r, g, b, a = p[x, y]
            if a == 0 or (r, g, b) in SKIN:
                continue
            l = lum((r, g, b))
            t = 0 if l < 60 else (1 if l < 100 else 2)
            p[x, y] = (rp[min(t, len(rp) - 1)][0], rp[min(t, len(rp) - 1)][1],
                       rp[min(t, len(rp) - 1)][2], 255)


def patch(im, col, spots=((9, 22), (17, 25))):
    """劳动布补丁：一小块方补丁 + 一圈暗缝线（1976 的穷）。"""
    for (x0, y0) in spots:
        for y in range(y0, y0 + 3):
            for x in range(x0, x0 + 4):
                if get(im, x, y)[3] > 0:
                    put(im, x, y, col if (x + y) % 3 else mix(col, (24, 22, 20), 0.3))
        for x in range(x0, x0 + 4):
            if get(im, x, y0 - 1)[3] > 0:
                put(im, x, y0 - 1, mix(col, (20, 18, 16), 0.45))


def collar(im, rp, y0=15, y1=16):
    """衬领 / 中山装立领：脖子那一横条换成浅色布，中间留一颗扣。"""
    for y in range(y0, y1 + 1):
        for x in range(12, 21):
            if get(im, x, y)[3] > 0:
                put(im, x, y, rp[1] if y == y0 else rp[0])
    put(im, 16, y0 + 1, rp[-1])


def chest_panel(im, rp, x0=13, x1=18, y0=17, y1=23):
    """敞口夹克里露出的毛衣：胸前一竖条（V 领感：越往上越窄）。"""
    for y in range(y0, y1 + 1):
        half = 1 if y < y0 + 2 else 2
        cx = (x0 + x1) // 2
        for x in range(cx - half, cx + half + 1):
            if get(im, x, y)[3] > 0:
                put(im, x, y, rp[1] if x < cx else rp[0])


def flatten_darks(im, thr=0.12):
    """近黑像素（描边线）拉成同一明度的灰。

    它们看着就是黑，HSV 的饱和度在 value<0.16 时没有视觉意义，却会把
    「平均饱和度」这个门禁数拖高（(10,17,9) 的 s=0.47）。只动这些像素。
    """
    p = im.load()
    for y in range(S):
        for x in range(S):
            r, g, b, a = p[x, y]
            if a == 0:
                continue
            mx = max(r, g, b)
            mn = min(r, g, b)
            if mx == 0 or mx / 255.0 > thr or mn == mx:
                continue
            t = int(round(0.299 * r + 0.587 * g + 0.114 * b))
            p[x, y] = (t, t, t, 255)


def zipper(im, col, y0=16, y1=25):
    """夹克拉链：正中一列亮线。"""
    for y in range(y0, y1 + 1):
        if get(im, 16, y)[3] > 0:
            put(im, 16, y, col)


# ---------------------------------------------------------------- 体形（沿用现有六人，不动）
def prof_a(y):
    return 0.94 if y < 18 else (0.96 if y < 26 else 1.0)


def prof_c(y):
    return 0.90 if y < 18 else (0.88 if y < 26 else 0.96)


def prof_d(y):
    return 1.14 if y < 18 else (1.08 if y < 26 else 1.0)


def prof_g(y):
    return 0.96 if y < 26 else 1.02


def prof_h(y):
    return 0.92 if y < 18 else (0.94 if y < 26 else 0.98)


def prof_i(y):
    return 1.06 if y < 18 else (1.04 if y < 26 else 1.0)


SHAPE = {
    "w1": dict(prof=prof_a, hunch=0.0, vs=0.98),
    "w2": dict(prof=prof_c, hunch=0.0, vs=1.0),
    "m1": dict(prof=prof_d, hunch=0.0, vs=1.0),
    "m2": dict(prof=prof_g, hunch=1.6, vs=0.95),
    "w3": dict(prof=prof_h, hunch=1.0, vs=0.95),
    "m3": dict(prof=prof_i, hunch=0.3, vs=0.97),
}

# ---------------------------------------------------------------- 任务书 §3 色板
IND26 = desat([(26, 34, 52), (36, 48, 72), (54, 70, 100), (78, 96, 126)], 0.92)  # 1926 靛蓝（E4 降饱和 8%）
IND51 = [(28, 36, 54), (44, 56, 78), (64, 78, 104)]                      # 1951 靛蓝偏深
GREYBLUE = [(70, 78, 92), (88, 96, 112), (110, 118, 136)]                # 灰蓝列宁装
ARMY = [(74, 78, 70), (96, 98, 88), (120, 122, 110)]                     # 军灰
ROBE = [(52, 52, 52), (72, 72, 70), (94, 94, 90)]                        # 深灰长衫
WORKBLUE = [(58, 72, 96), (74, 88, 110), (96, 110, 132)]                 # 劳动布蓝
JACKET01 = desat([(44, 56, 86), (62, 76, 110)], 0.85)                   # 蓝涤纶夹克（按 E4 降饱和 15%）
SWEATER = [(104, 102, 96), (128, 126, 118)]                              # 灰毛衣
ZHONGSHAN = [(46, 46, 50), (66, 66, 70), (88, 88, 92)]                   # 深灰中山装
CARDIGAN = [(62, 62, 66), (84, 84, 88), (108, 108, 112)]                 # 深灰开衫
GREENJK = [(52, 68, 56), (74, 94, 78)]                                   # 墨绿夹克

SCARF26 = [(150, 146, 136), (176, 172, 160), (198, 194, 182)]            # 头巾灰
SCARF51 = [(176, 172, 160), (198, 194, 182), (214, 210, 198)]            # 头巾灰白
# 1976 农妇头巾：§3 只给了衣料与补丁，头巾取跟劳动布蓝同调的蓝灰（浅白头巾会顶破 E4 明度线）
SCARF76 = [(70, 80, 94), (94, 104, 118), (118, 126, 140)]
APRON26 = [(176, 172, 158), (198, 194, 182)]
APRON76 = [(196, 196, 186), (214, 214, 204)]                             # 的确良
HAIR_BLACK = [(26, 22, 24), (44, 38, 40)]
HAIR_GREY = [(112, 110, 104), (140, 138, 132), (168, 166, 160), (194, 192, 186)]
HAIR_WHITE = [(132, 130, 124), (158, 156, 150), (184, 182, 176), (206, 204, 198)]
PANTS_BLACK = [(24, 22, 20), (34, 32, 30), (46, 44, 42)]
PATCH_CLOTH = (110, 92, 64)
SHIRT_CLOTH = (176, 172, 158)


def derive_gold(rp):
    """纽扣/扣眼高光：从主色最亮一阶往暖灰提，别抢主色。"""
    return [mix(rp[-1], (150, 146, 128), 0.55),
            mix(rp[-1], (186, 182, 164), 0.7),
            mix(rp[-1], (214, 210, 194), 0.85)]


# (id, frame) → 一组参数。frame 抄 data/npc.json。
LOOKS = {
    ("w1", "a1_1926"): dict(
        cloth=IND26, hair=SCARF26, prop="scarf",
        eye=((52, 38, 32), (168, 138, 118)),
        note="1926 农妇：靛蓝棉袄 + 灰头巾"),
    ("w2", "a1_1926"): dict(
        cloth=IND26, hair=ramp(*HAIR_BLACK), prop="bun+apron", apron=APRON26,
        eye=((34, 26, 30), (120, 96, 110)),
        note="1926 年轻媳妇：靛蓝 + 白围裙 + 黑盘髻"),
    ("w1", "a2_1951"): dict(
        cloth=IND51, hair=SCARF51, prop="scarf", trouser=PANTS_BLACK,
        eye=((52, 38, 32), (168, 138, 118)),
        note="1951 农妇：靛蓝偏深 + 头巾灰白 + 黑裤"),
    ("w2", "a2_1951"): dict(
        cloth=GREYBLUE, hair=ramp(*HAIR_BLACK), prop="bun+apron", apron=APRON26,
        eye=((34, 26, 30), (120, 96, 110)),
        note="1951 年轻媳妇：灰蓝列宁装 + 白围裙"),
    ("m1", "a2_1951"): dict(
        cloth=ARMY, hair=[(46, 40, 32), (66, 58, 46), (86, 76, 62), (108, 98, 82)],
        prop=None, collar=[(150, 146, 132), SHIRT_CLOTH, (198, 194, 178)],
        eye=((42, 32, 26), (120, 104, 88)), short_hair=True,
        skin=[(96, 60, 40), (130, 86, 56), (170, 118, 78), (196, 146, 102)],
        skin_hi=[(188, 142, 100), (204, 164, 122), (216, 180, 140)],
        note="1951 壮年男：军灰 + 白粗布衬领（短发、晒黑）"),
    ("m2", "a2_1951"): dict(
        cloth=ROBE, hair=HAIR_GREY, prop="cane", short_hair=True,
        eye=((70, 74, 78), (150, 158, 164)),
        skin=[(78, 48, 32), (108, 68, 44), (146, 98, 64), (174, 122, 84)],
        skin_hi=[(170, 128, 90), (188, 148, 108), (200, 166, 128)],
        note="1951 老汉：深灰长衫 + 白发短发（无胡） + 手杖"),
    ("w1", "a3_1976"): dict(
        cloth=WORKBLUE, hair=SCARF76, prop="scarf", patch=PATCH_CLOTH,
        eye=((52, 38, 32), (168, 138, 118)),
        note="1976 农妇：劳动布蓝 + 补丁 + 头巾"),
    ("w2", "a3_1976"): dict(
        cloth=WORKBLUE, hair=ramp(*HAIR_BLACK), prop="bun+apron", apron=APRON76,
        eye=((34, 26, 30), (120, 96, 110)),
        note="1976 年轻媳妇：劳动布蓝 + 的确良白围裙"),
    ("m1", "a4_2001"): dict(
        cloth=JACKET01, hair=[(44, 38, 32), (64, 56, 46), (84, 74, 60), (104, 94, 78)],
        prop=None, sweater=SWEATER, zipper=(150, 160, 186), short_hair=True,
        eye=((42, 32, 26), (120, 104, 88)),
        skin=[(94, 58, 38), (128, 84, 54), (168, 116, 76), (194, 144, 100)],
        skin_hi=[(186, 140, 98), (202, 162, 120), (214, 178, 138)],
        note="2001 壮年男：蓝涤纶夹克 + 灰毛衣 + 拉链（短发、晒黑）"),
    ("m2", "a4_2001"): dict(
        cloth=ZHONGSHAN, hair=HAIR_WHITE, prop=None, collar=ZHONGSHAN, short_hair=True,
        eye=((70, 74, 78), (150, 158, 164)),
        skin=[(76, 46, 30), (106, 66, 42), (144, 96, 62), (172, 120, 82)],
        skin_hi=[(168, 126, 88), (186, 146, 106), (198, 164, 126)],
        note="2001 老汉：深灰中山装 + 白发短发（无胡、无手杖）"),
    ("w3", "a5_2026"): dict(
        cloth=CARDIGAN, hair=HAIR_WHITE, prop=None,
        eye=((60, 48, 40), (150, 130, 112)),
        note="2026 老妇：深灰开衫 + 白发"),
    ("m3", "a5_2026"): dict(
        cloth=GREENJK, hair=HAIR_GREY, prop="straw", short_hair=True,
        eye=((40, 36, 32), (110, 104, 96)),
        skin=[(82, 50, 32), (112, 70, 44), (150, 102, 66), (180, 128, 86)],
        skin_hi=[(174, 130, 92), (192, 152, 112), (204, 170, 132)],
        note="2026 老汉：墨绿夹克 + 草帽（短发、晒黑）"),
}

ORDER = [("w1", "a1_1926"), ("w2", "a1_1926"),
         ("w1", "a2_1951"), ("w2", "a2_1951"), ("m1", "a2_1951"), ("m2", "a2_1951"),
         ("w1", "a3_1976"), ("w2", "a3_1976"),
         ("m1", "a4_2001"), ("m2", "a4_2001"),
         ("w3", "a5_2026"), ("m3", "a5_2026")]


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


def readback(im):
    """脸周压暗 + 轮廓压暗 —— 浅发色老人全靠这一圈才认得出脸。

    皮肤掩码**在这张变换后的图上现取**（皮肤色不被 remap 改动，颜色还在）；
    用原画坐标的掩码在 hunch/vs 变形后会偏 2~3px，m2/w3 的脸就整块糊进白发里。
    """
    p = im.load()
    skin = set()
    for y in range(S):
        for x in range(S):
            if p[x, y][3] == 0:
                continue
            if p[x, y][:3] in SKIN or p[x, y][:3] in SKIN_HI_RAMP:
                skin.add((x, y))
    # 挨着皮肤、且本身很亮（白发 / 白胡）的那一圈压暗 —— 把脸从白发里抠出来
    for (x, y) in skin:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if not (0 <= nx < S and 0 <= ny < S):
                continue
            r, g, b, a = p[nx, ny]
            if a == 0 or (nx, ny) in skin:
                continue
            if lum((r, g, b)) > 110:
                p[nx, ny] = (int(r * 0.58), int(g * 0.58), int(b * 0.58), a)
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


def desat(cols, k=0.25):
    """肤色往自身亮度混一点，压掉饱和度 —— E4 门禁要求 1926~2001 四档平均 sat<=0.30，
    加深肤色会把 sat 顶上去（m1_a4 曾到 0.3075）。只动肤色，不动衣料。"""
    out = []
    for (r, g, b) in cols:
        l = int(0.299 * r + 0.587 * g + 0.114 * b)
        out.append((int(r + (l - r) * k), int(g + (l - g) * k), int(b + (l - b) * k)))
    return out


def ear(im, skin_cols, skin_ramp, rows=(9, 10), depth=2):
    """在发际线挖一只耳朵。

    定位口径：不是"最右的头发像素"（那是额前刘海，会在脑门上挖洞），
    而是**该行脸皮的左边界**（原画 SKIN/SKIN_HI 的下标），往左 depth px 涂皮肤，
    最左一像素用暗一档当耳廓阴影。这个位置正好落在头发与脸的接缝上。
    """
    p = im.load()
    mid = skin_ramp[min(len(skin_ramp) - 1, len(skin_ramp) // 2)]
    dk = skin_ramp[max(0, len(skin_ramp) // 2 - 1)]
    for r in rows:
        fx = -1
        for x in range(S):
            q = p[x, r]
            if q[3] > 0 and q[:3] in skin_cols:
                fx = x                      # 取**最右**的皮肤像素：角色朝左，耳朵在脸的右边
        if fx < 0:
            continue
        for k in range(depth):
            x = fx + 1 + k
            if x >= S:
                break
            c = dk if k == depth - 1 else mid
            p[x, r] = (c[0], c[1], c[2], 255)


HX_MALE = {6: 13, 7: 13, 8: 12, 9: 11, 10: 10, 11: 9, 12: 8}


def male_face(im, skin_ramp, hair_mask, ear_dark=None):
    """男性短发：把头部 y6..12 里"后脑"的头发改回脸皮，脸往后扩到发际线。

    为什么不能只"往下截断"：主角原画是及肩长发，脸只占最右三分之一，
    截断只是把下半截换成衣领色，多出一条横带，头发照样盖满整个头。
    做法是把每行发际线左侧的头发按**自身亮度**映射到肤色阶——保留原画的
    明暗结构，所以不会糊成一块平色；然后在发际线上挖耳朵。
    """
    p = im.load()
    n = len(skin_ramp)
    dark = ear_dark or skin_ramp[max(0, n // 2 - 1)]
    for r, hx in HX_MALE.items():
        for x in range(hx, 15):
            q = p[x, r]
            # 不能再用颜色判"这是不是头发"——此处头发已被 remap 成新色阶，
            # 拿原画色集合去比必然全不命中（ear() 就栽在这上面）。
            # 用原画算出来的 hair_mask。
            if q[3] == 0 or (x, r) not in hair_mask:
                continue
            f = lum(q[:3]) / 255.0
            c = skin_ramp[min(n - 1, max(0, int(round(f * (n - 1)))))]
            p[x, r] = (c[0], c[1], c[2], 255)
        # 耳朵：贴在发际线左缘两像素
        for k in (1, 2):
            x = hx - k
            if 0 <= x < S and p[x, r][3] > 0 and r in (9, 10):
                p[x, r] = (dark[0], dark[1], dark[2], 255)


def short_hair(im, mask, cloth_rp, cut_y=13):
    """男性短发：主角原画是及肩长发，这里把 y>=cut_y 的头发像素换成**同行最近的
    衣料色**（先右后左），只留头壳那一圈（齐耳）。剪影不动 —— 那一块本来就是肩膀。
    用邻色而不是色板中值：色板中值比实际外套亮一档，会糊出一块浅灰补丁。
    """
    p = im.load()
    mid = cloth_rp[min(len(cloth_rp) - 1, len(cloth_rp) // 2)]
    n = 0
    for (x, y) in mask:
        if y < cut_y:
            continue
        col = None
        for dx in (1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 6, -6, 7, -7, 8, -8):
            xx = x + dx
            if 0 <= xx < S:
                q = p[xx, y]
                if q[3] > 0 and (xx, y) not in mask and q[:3] not in SKIN and q[:3] not in SKIN_HI:
                    col = q
                    break
        if col is None:
            col = (mid[0], mid[1], mid[2], 255)
        # 后脑/肩膀这一块本来是背光面：往亮度混 30% 再压到 0.92，别把外套色的
        # 高饱和原样搬过来（E4 门禁按 HSV S=(max-min)/max 算，搬原色会顶破 0.30）
        l = 0.299 * col[0] + 0.587 * col[1] + 0.114 * col[2]
        q = [int((col[i] + (l - col[i]) * 0.30) * 0.92) for i in range(3)]
        p[x, y] = (q[0], q[1], q[2], 255)
        n += 1
    return n


def build(cid, fid):
    s = SHAPE[cid]
    d = LOOKS[(cid, fid)]
    cloth = ramp(*d["cloth"])
    im = load()
    if s["vs"] != 1.0:
        im = vscale(im, s["vs"])
    im = hwarp(im, s["prof"], s["hunch"])
    # 头部（y<14）不参与衣料重映射：原画头顶有若干像素的色值恰好落在 CLOTH 集合里，
    # 一起重映射会在脑袋上糊一块外套色，读成"头盔上的补丁"。
    remap(im, set(CLOTH), cloth, ymin=14)
    remap(im, set(GOLD), derive_gold(cloth))
    # 注意：SHIRT / SKIN_HI 那三色其实是**脸部高光**（y6..12 的 W 区），不能当衣料重映射，
    # 否则整张脸会被染成外套色 —— 这是第一版翻车的原因。
    remap(im, set(SKIN_HI), SKIN_HI_RAMP)

    if d.get("trouser"):
        trouser(im, ramp(*d["trouser"]))
    if d.get("patch"):
        patch(im, d["patch"])
    if d.get("collar"):
        collar(im, ramp(*d["collar"]))
    if d.get("sweater"):
        chest_panel(im, ramp(*d["sweater"]))
    if d.get("zipper"):
        zipper(im, d["zipper"])

    prop = d["prop"] or ""
    hair_mask = {(x, y) for y in range(S) for x in range(S)
                 if im.getpixel((x, y))[3] > 0 and im.getpixel((x, y))[:3] in HAIR}
    if "scarf" in prop:
        headscarf(im, d["hair"] if len(d["hair"]) >= 3 else ramp(*d["hair"]))
    elif "straw" in prop:
        strawhat(im, ramp(*d["hair"]))
    elif "bun" in prop:
        bun(im, ramp(*d["hair"]))
    else:
        remap(im, set(HAIR), ramp(*d["hair"]))
    if d.get("short_hair"):
        short_hair(im, hair_mask, cloth, cut_y=d.get("cut_y", 13))
    if d.get("skin"):
        remap(im, set(SKIN), ramp(*desat(d["skin"], 0.34)))
    if d.get("skin_hi"):
        remap(im, set(SKIN_HI), ramp(*desat(d["skin_hi"], 0.30)))
    if d.get("short_hair"):
        male_face(im, ramp(*desat(d["skin"], 0.34)), hair_mask)
    if "beard" in prop:
        beard(im, ramp(*d["hair"]))
    if "cane" in prop:
        cane(im)
    if "apron" in prop:
        apr = d.get("apron") or APRON26
        apron(im, ramp(*apr))
    eyes(im, d["eye"][0], d["eye"][1])
    readback(im)
    flatten_darks(im)
    im = im.transpose(Image.FLIP_LEFT_RIGHT)      # 默认朝左
    bb = im.getbbox()
    im = im.crop(bb)
    k = min(2.0, 32.0 / im.width)                 # 内容超过 16 宽就压一点，别裁掉手脚
    im = im.resize((max(1, int(round(im.width * k))),
                    max(1, int(round(im.height * k)))), Image.NEAREST)
    out = Image.new("RGBA", (32, OUT), (0, 0, 0, 0))
    out.alpha_composite(im, ((32 - im.width) // 2, OUT - im.height))
    deskin(out)                                   # 脸框外的肤色斑点 → 同行衣料色
    return out


SKIN_ALL = set(SKIN) | set(SKIN_HI_RAMP)


def deskin(im, y0=15, y1=25, xmax=13):
    """脸框（y0..y1 且 x<=xmax）之外的皮肤色像素，一律换成同行最近的衣料色。

    这些点不是皮肤：原画用肤色系的 (158,112,99)/(170,102,93)/(238,193,156)
    做衣料抖动，缩到 64 高之后在裆部/靴子上变成一坨粉红，1x 下也看得见。
    脸部那 6x6 必须保住（那是唯一的五官）。
    """
    p = im.load()
    W, H = im.size
    src = [[p[x, y] for x in range(W)] for y in range(H)]
    n = 0
    for y in range(H):
        for x in range(W):
            r, g, b, a = src[y][x]
            if a == 0 or (r, g, b) not in SKIN_ALL:
                continue
            if y0 <= y <= y1 and x <= xmax:       # 脸：不许动
                continue
            rep = None
            for dx in (1, -1, 2, -2, 3, -3, 4, -4, 6, -6, 8, -8):
                nx = x + dx
                if 0 <= nx < W:
                    q = src[y][nx]
                    if q[3] > 0 and q[:3] not in SKIN_ALL:
                        rep = q
                        break
            if rep is None:
                for dy in (-1, 1, -2, 2, -3, 3):
                    ny = y + dy
                    if 0 <= ny < H:
                        q = src[ny][x]
                        if q[3] > 0 and q[:3] not in SKIN_ALL:
                            rep = q
                            break
            if rep is not None:
                p[x, y] = (rep[0], rep[1], rep[2], a)
                n += 1
    return n


def sheet(tiles):
    """12 张 8 倍拼图（6×2），带 id_frame 标签，供人眼过一遍。"""
    z = 8
    tw, th = 32 * z, OUT * z
    pad, gap, cap = 12, 10, 22
    cols, rows = 6, 2
    W = pad * 2 + cols * tw + (cols - 1) * gap
    H = pad * 2 + rows * (th + cap) + (rows - 1) * gap
    out = Image.new("RGBA", (W, H), (44, 42, 38, 255))
    dr = ImageDraw.Draw(out)
    try:
        font = ImageFont.load_default(size=16)
    except Exception:
        font = ImageFont.load_default()
    for i, (cid, fid) in enumerate(ORDER):
        cx = i % cols
        cy = i // cols
        x = pad + cx * (tw + gap)
        y = pad + cy * (th + cap + gap)
        t = tiles[i].resize((tw, th), Image.NEAREST)
        # 棋盘底，透明处看得见
        for by in range(0, th, z * 4):
            for bx in range(0, tw, z * 4):
                col = (60, 58, 54, 255) if (bx // (z * 4) + by // (z * 4)) % 2 == 0 else (54, 52, 48, 255)
                dr.rectangle([x + bx, y + by, x + bx + z * 4 - 1, y + by + z * 4 - 1], fill=col)
        out.alpha_composite(t, (x, y))
        dr.text((x + 2, y + th + 4), "%s_%s" % (cid, fid), fill=(226, 222, 210, 255), font=font)
    out.convert("RGB").save(SHOT)
    return out


def stats(path):
    import colorsys
    im = Image.open(path).convert("RGBA")
    px = list(im.getdata())
    op = [q for q in px if q[3] > 0]
    ss, vv = [], []
    for r, g, b, a in op:
        h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
        ss.append(s)
        vv.append(v)
    hist = {}
    for q in op:
        hist[q[:3]] = hist.get(q[:3], 0) + 1
    top = sorted(hist.items(), key=lambda kv: -kv[1])[:3]
    return len(op), sum(ss) / len(ss), sum(vv) / len(vv), top


def main():
    write = "--write" in sys.argv
    do_stat = "--stat" in sys.argv
    tiles = [build(cid, fid) for cid, fid in ORDER]
    sheet(tiles)
    if write:
        for (cid, fid), t in zip(ORDER, tiles):
            t.save("assets/npc/%s_%s.png" % (cid, fid))
    if do_stat:
        for cid, fid in ORDER:
            p = "assets/npc/%s_%s.png" % (cid, fid)
            n, sat, val, top = stats(p)
            print("%-12s opaque=%4d  sat=%.3f  val=%.3f  top=%s" % (
                "%s_%s" % (cid, fid), n, sat, val,
                ", ".join("#%02x%02x%02x x%d" % (c[0], c[1], c[2], k) for c, k in top)))
    print("ok", "written" if write else "preview", "tiles=%d" % len(tiles))


if __name__ == "__main__":
    main()