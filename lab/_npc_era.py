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
# 原画头发其实有**两个色系**：暖褐（HAIR 那七档）和中性灰（下面这组）。
# HAIR 只列了褐色，于是灰发像素一直原样漏过去——这就是 w2 脑袋上那块灰的来源
# （用户 2026-11-27：头发凸起一块）。只在头部行（y<14）把灰发并进发色阶，
# 不然会把 m2 的灰长衫、w1 的白围裙一起染掉。
HAIR_NEUTRAL = [(61, 61, 60), (74, 74, 74), (100, 100, 99), (125, 125, 124),
                (149, 149, 148), (197, 197, 194)]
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


def remap(im, cols, rp, ymin=0, ymax=None):
    """把 cols 里的颜色按亮度映射到 rp（保留明暗阶数与形状）。ymax 给时只处理 ymin..ymax-1。"""
    p = im.load()
    if not rp:
        return
    ls = sorted(lum(c) for c in cols)
    lo, hi = ls[0], ls[-1]
    ystop = S if ymax is None else min(ymax, S)
    for y in range(ymin, ystop):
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
    """盘髻：贴在**后脑勺**（原画面朝右，后脑在 x21 之后）的一个小圆髻。

    2026-11-27 之前这里是「x18..22 / y0..2 涂一块 5×3 的色块」——那块是凭空长在头顶上的，
    用户一眼就看出「头发凸起了一块」。改成脑后圆髻后，头顶轮廓回到原画的弧线。
    """
    remap(im, set(HAIR), rp)
    cx, cy, r = 23.0, 8.0, 2.6
    for y in range(4, 13):
        for x in range(19, 28):
            d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
            if d > r:
                continue
            # 左上受光、右下背光，两档就够（32px 下再多是噪点）
            c = rp[2] if (x - cx) + (y - cy) < -0.8 else (rp[1] if (x - cx) + (y - cy) < 1.2 else rp[0])
            put(im, x, y, c)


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
HAIR_BLACK = [(27, 22, 20), (52, 42, 34), (84, 68, 51), (114, 93, 71)]
# 2026-11-27：原来只有 (26,22,24)~(44,38,40) 两档，亮度跨度 18，ramp 出来的四阶肉眼看不出差别，
# 黑发在 1× 下读成"一整块黑"（用户原话"长得太奇怪"）。四档跨度 87，既保住黑发观感又有发丝层次。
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
        cloth=IND26, hair=ramp(*HAIR_BLACK), prop="bun+apron", smooth_left={0: 6, 1: 5, 2: 4, 3: 3, 4: 3, 5: 2, 6: 2, 7: 2}, apron=APRON26,
        eye=((34, 26, 30), (120, 96, 110)),
        note="1926 年轻媳妇：靛蓝 + 白围裙 + 黑盘髻"),
    ("w1", "a2_1951"): dict(
        cloth=IND51, hair=SCARF51, prop="scarf", trouser=PANTS_BLACK,
        eye=((52, 38, 32), (168, 138, 118)),
        note="1951 农妇：靛蓝偏深 + 头巾灰白 + 黑裤"),
    ("w2", "a2_1951"): dict(
        cloth=GREYBLUE, hair=ramp(*HAIR_BLACK), prop="bun+apron", smooth_left={0: 6, 1: 5, 2: 4, 3: 3, 4: 3, 5: 2, 6: 2, 7: 2}, apron=APRON26,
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
        cloth=WORKBLUE, hair=ramp(*HAIR_BLACK), prop="bun+apron", smooth_left={0: 6, 1: 5, 2: 4, 3: 3, 4: 3, 5: 2, 6: 2, 7: 2}, apron=APRON76,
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
            # 阈值从 110 提到 150：暗发人物（w2 深褐）不需要这圈压暗，
            # 压了会在脸周留一条中性灰带（用户 2026-11-27 说的"头发凸起一块"就是这个）。
            # 白发老人（m2/w3）亮度 178 仍会被压，抠脸效果不变。
            if lum((r, g, b)) > 150:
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


def dehorn(im, band=30):
    """剪掉脑袋上凸出来的"犄角"。

    原画的脸部高光色 (213,200,170) 有几颗漏到了头壳最左缘（后脑/鬓角），
    readback() 把它压成 (166,156,132) 这种暖褐色，缩到 32 宽后就是一根
    2×4 的小突起，1× 下像牛角/犄角（用户 2026-11-27 指出）。

    deskin() 治它治不干净：那块正好落在 deskin 的"脸框"保护区内，
    不能整块刷掉（会连脸一起没）。这里只处理**每行最左边一两列**，
    并且只认那几种暖褐色 —— 脸内部的明暗阶一律不动。
    """
    p = im.load()
    W, H = im.size
    tan = ((166, 156, 132), (188, 177, 156), (184, 184, 177))
    def is_tan(c):
        return min((c[0] - t[0]) ** 2 + (c[1] - t[1]) ** 2 + (c[2] - t[2]) ** 2 for t in tan) <= 26 * 26
    n = 0
    for y in range(min(band, H)):
        xs = [x for x in range(W) if p[x, y][3] > 0]
        if not xs:
            continue
        x0 = xs[0]
        for k in (0, 1):
            x = x0 + k
            if x >= W or p[x, y][3] == 0:
                break
            if not is_tan(p[x, y][:3]):
                break
            rep = None
            for dx in (2, 3, 4):
                nx = x + dx
                if nx < W and p[nx, y][3] > 0 and not is_tan(p[nx, y][:3]):
                    rep = p[nx, y]
                    break
            if rep is not None:
                p[x, y] = (rep[0], rep[1], rep[2], p[x, y][3])
                n += 1
    return n


# ------------------------------------------------- 削平头顶凸出的一块（2026-11-27）
# 用户反馈 w2「头发凸起了一块」。实测成品左边缘：y0..5 从 x0 起、y6..7 缩到 x4、y8 又回到 x2
# ⇒ 头顶左上一个多出来的方块（来自原画后脑那撮高光的外沿，镜像后跑到正面）。
# 做法：按行给定左边界，左边清成透明、缺口处从右侧搬色补上、新边缘压暗一档当描边。
# 只对 profile 里点到的行动刀，其余行（含 y8 以后本来就有描边的）不碰，免得描边叠两遍变黑。
def smooth_left(im, profile):
    p = im.load()
    W, H = im.size
    for y in sorted(profile.keys()):
        if not (0 <= y < H):
            continue
        want = int(profile[y])
        for x in range(0, min(want, W)):
            if p[x, y][3] > 0:
                p[x, y] = (0, 0, 0, 0)
        first = None
        for x in range(want, W):
            if p[x, y][3] > 0:
                first = x
                break
        if first is None:
            continue
        col = p[first, y]
        for x in range(want, first):
            p[x, y] = col
        r, g, b, a = p[want, y]
        p[want, y] = (int(r * 0.62), int(g * 0.62), int(b * 0.62), a)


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
    # 灰发并入发色阶：只动头部行，否则 m2 灰长衫 / w1 白围裙会被一起染色
    remap(im, set(HAIR_NEUTRAL), ramp(*d["hair"]), ymax=14)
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
    # N4：西幻三件套（高立领／过胯长下摆／高筒皮靴）→ 中国乡土服饰。必须放在 deskin 之后，
    # 否则低领露出的脖子会被 deskin 当"脸框外的肤色斑点"刷回衣料色。
    n4 = N4.get((cid, fid)) or {}
    low_collar(out, n4, cloth, d)
    redress(out, n4, cloth)
    dehorn(out)
    if d.get("smooth_left"):
        smooth_left(out, d["smooth_left"])
    if d.get("cut_top"):
        cut_top(out, d["cut_top"])
    return out


def cut_top(im, n, corner=2):
    """把头顶 n 行切掉、新顶边两端削圆、重新描边（底部锚定不变）。

    用户 2026-11-27：w2 头顶那块"凸起"看着奇怪。原画发型是给**三头身 chibi** 画的，
    发量占了整个头壳 15 行（脸只有 10 行），派生到我们更瘦的体形上就成了一坨帽子。
    切掉 n 行后头发与脸的比例回到 1:1 左右。
    """
    w, h = im.size
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.alpha_composite(im, (0, -n))
    p = out.load()
    top = None
    for y in range(h):
        if any(p[x, y][3] > 0 for x in range(w)):
            top = y
            break
    if top is None:
        return out
    for i in range(corner):
        y = top + i
        xs = [x for x in range(w) if p[x, y][3] > 0]
        if not xs:
            continue
        lim = i + 1
        for x in range(xs[0], min(xs[0] + lim, w)):
            p[x, y] = (0, 0, 0, 0)
        for x in range(max(xs[-1] - lim + 1, 0), xs[-1] + 1):
            p[x, y] = (0, 0, 0, 0)
    snap = out.copy()
    q = snap.load()
    for y in range(h):
        for x in range(w):
            if q[x, y][3] == 0:
                continue
            if any(not (0 <= x + dx < w and 0 <= y + dy < h) or q[x + dx, y + dy][3] == 0
                   for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                r, g, b, a = q[x, y]
                p[x, y] = (int(r * 0.62), int(g * 0.62), int(b * 0.62), a)
    return out


SKIN_ALL = set(SKIN) | set(SKIN_HI_RAMP)

# 原画里被当"脸部高光"用的三色（(213,200,170) 等）也来自肤色族，
# 但 readback() 的 ×0.78/×0.58 会把它们压成 SKIN_ALL 里没有的暖褐色
# ——(213,200,170)×0.78=(166,156,132)，正是后脑勺那块"犄角"的颜色。
# 只加原始色不够，必须把压暗后的成品色一并纳入判定族。
FACE_HI = ((213, 200, 170), (236, 236, 227), (242, 227, 201))
SKIN_FAMILY = set(SKIN_ALL)
for _c in FACE_HI:
    SKIN_FAMILY.add(_c)
    for _k in (0.78, 0.58):
        SKIN_FAMILY.add(tuple(int(v * _k) for v in _c))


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
            if a == 0:
                continue
            # 用「离肤色族最近距离」判定，不用集合精确匹配：
            # readback() 的 ×0.58/×0.78 会把肤色压成 SKIN_ALL 里没有的颜色，
            # 精确匹配就漏过去了 —— 后脑勺那块就是这样留下一个 2×4 的浅肉色补丁，
            # 1× 下看着像犄角/秃斑（用户 2026-11-27 指出）。
            if (r, g, b) not in SKIN_FAMILY and min(
                    (r - c[0]) ** 2 + (g - c[1]) ** 2 + (b - c[2]) ** 2 for c in SKIN_FAMILY) > 34 * 34:
                continue
            if y0 <= y <= y1 and x <= xmax:       # 脸：不许动
                continue
            rep = None
            for dx in (1, -1, 2, -2, 3, -3, 4, -4, 6, -6, 8, -8):
                nx = x + dx
                if 0 <= nx < W:
                    q = src[y][nx]
                    if q[3] > 0 and q[:3] not in SKIN_FAMILY:
                        rep = q
                        break
            if rep is None:
                for dy in (-1, 1, -2, 2, -3, 3):
                    ny = y + dy
                    if 0 <= ny < H:
                        q = src[ny][x]
                        if q[3] > 0 and q[:3] not in SKIN_FAMILY:
                            rep = q
                            break
            if rep is not None:
                p[x, y] = (rep[0], rep[1], rep[2], a)
                n += 1
    return n


# ------------------------------------------------- N4：把西幻服装修成中国乡土服饰
# 原画有结构性问题（不是配色问题）：①高立领包到下巴，领口有金饰；②下摆直筒拖到胯下，
# 读成连衣裙/长袍；③高筒皮靴，腿下就是一坨黑。改色救不了形状，这三块必须重画。
#
# 为什么裤/鞋在 out(32×64) 空间画：
#   C2/E8/E9 的验收口径就是成品的**绝对行号**（领口 y26..31、鞋 y58..63）；
#   在源 32×32 里画完还要过 flip / bbox / k 缩放 / 居中，落点算不准。
#   而且腿的位置随体形（prof/vs/hunch）逐人不同，所以腿按**连通块**取，不写死行号。
#
# 为什么每个色带至少 2 行：下摆以下的行是 2 行一组的重复块（源 32 高放大到 64），
# 只画 1 行会在一个 2px 块里劈成两色，1× 下就是一条毛刺。色带一律 2 行起。

# 鞋三档：面 + 底两种层次。面的最暗一阶 max(r,g,b) 必须 >= 44 ——
# E9 把 max<40 记成"纯黑"，布鞋/解放鞋得有鞋面+鞋底两层，不能整块算黑。
SHOE = {
    "cloth":   ([(50, 46, 42), (64, 59, 52), (78, 72, 64)],
                [(124, 118, 104), (144, 138, 122), (164, 158, 140)]),   # 圆口布鞋：黑面白底
    "jiefang": ([(52, 54, 50), (66, 68, 62), (84, 86, 78)],
                [(118, 116, 106), (138, 136, 124), (158, 156, 142)]),   # 解放鞋：军绿面胶底
    "sneaker": ([(54, 54, 60), (68, 68, 76), (86, 86, 94)],
                [(140, 140, 132), (166, 166, 158), (188, 188, 180)]),   # 球鞋：白帮
}

# 每人一份：(cid, fid) -> dict(pants=三阶, shoe=档名, wrap=扎腿带, band=下摆镶边)
# 裤子一律压在 sat<=0.22：E4 是**整张平均** sat<=0.30 / val<=0.50，裤子面积占 1/4 以上，
# 色号一野就会把整张顶出界。
N4 = {
    ("w1", "a1_1926"): dict(pants=[(74, 68, 56), (92, 86, 70), (110, 102, 84)],
                            shoe="cloth", wrap=True),
    ("w2", "a1_1926"): dict(pants=[(62, 60, 56), (78, 76, 70), (94, 92, 84)],
                            shoe="cloth", wrap=True),
    ("w1", "a2_1951"): dict(pants=[(58, 56, 52), (72, 70, 64), (88, 86, 78)],
                            shoe="cloth", wrap=True),
    ("w2", "a2_1951"): dict(pants=[(64, 62, 58), (80, 78, 72), (96, 94, 86)],
                            shoe="cloth", wrap=True),
    ("m1", "a2_1951"): dict(pants=[(72, 78, 88), (86, 92, 102), (100, 106, 116)],
                            shoe="jiefang", wrap=True),
    ("m2", "a2_1951"): dict(pants=[(64, 62, 58), (80, 78, 72), (96, 94, 86)],
                            shoe="cloth", wrap=True),
    ("w1", "a3_1976"): dict(pants=[(46, 48, 52), (60, 62, 66), (74, 76, 80)],
                            shoe="jiefang", wrap=True),
    ("w2", "a3_1976"): dict(pants=[(46, 48, 52), (60, 62, 66), (74, 76, 80)],
                            shoe="jiefang", wrap=True),
    ("m1", "a4_2001"): dict(pants=[(44, 48, 56), (56, 60, 68), (70, 74, 82)],
                            shoe="sneaker", wrap=False),
    ("m2", "a4_2001"): dict(pants=[(58, 58, 60), (72, 72, 74), (86, 86, 88)],
                            shoe="cloth", wrap=False),
    ("w3", "a5_2026"): dict(pants=[(46, 46, 48), (60, 60, 62), (74, 74, 76)],
                            shoe="cloth", wrap=False),
    ("m3", "a5_2026"): dict(pants=[(58, 56, 52), (72, 70, 64), (86, 84, 78)],
                            shoe="sneaker", wrap=False),
}


def _clothlike(q, cloth, tol=36):
    """这块像素像不像这件衣服（用来避开围裙/头巾/手杖：那些不是衣料，别跟着改色）。"""
    return q[3] > 0 and lum(q) <= lum(cloth[-1]) + tol


def _shade(cols, px, floor_l=16.0, span=160.0):
    """把原像素的亮度线性映射到校色阶之间。

    用固定一阶硬刷会抹平原画的褶皱明暗：颜色数和内部边数都会掉（C3 要求不低于改前），
    1× 下整条腿就是一块死色。按亮度插值既换色相又保住明暗层次。
    """
    rp = ramp(*cols)
    m = max(1, len(rp) - 1)
    t = (lum(px) - floor_l) / span
    t = 0.0 if t < 0 else (0.999 if t > 1 else t)
    f = t * m
    i = int(f)
    return mix(rp[i], rp[min(m, i + 1)], f - i)


def _comps(im, y0, y1):
    """y0..y1 带内的 8 邻不透明连通块。

    走路姿势下前脚底在 y59、后脚底在 y63（抬起那条腿更短），写死"鞋=58..63"会把
    前脚画到小腿上；按连通块取各自的底行才对。
    """
    p = im.load()
    W = im.width
    seen = set()
    got = []
    for y in range(y0, y1 + 1):
        for x in range(W):
            if p[x, y][3] == 0 or (x, y) in seen:
                continue
            st = [(x, y)]
            seen.add((x, y))
            pts = []
            while st:
                cx, cy = st.pop()
                pts.append((cx, cy))
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        nx, ny = cx + dx, cy + dy
                        if (dx or dy) and y0 <= ny <= y1 and 0 <= nx < W \
                                and (nx, ny) not in seen and p[nx, ny][3] > 0:
                            seen.add((nx, ny))
                            st.append((nx, ny))
            xs = [q[0] for q in pts]
            ys = [q[1] for q in pts]
            got.append(dict(pts=pts, x0=min(xs), x1=max(xs), y0=min(ys), y1=max(ys)))
    return got


def _rowspan(p, y, x0, x1):
    """某一行在 [x0,x1] 里的不透明跨度（找不到返回 None）。"""
    a = b = None
    for x in range(x0, x1 + 1):
        if p[x, y][3] > 0:
            if a is None:
                a = x
            b = x
    return None if a is None else (a, b)


def low_collar(im, n4, cloth, look):
    """低圆领：把"高立领"那段亮带换成露出来的脖子。

    原画的立领在成品 y26..31（正是 E8 的判定区）是一段亮灰带，从下巴直挂到胸口。
    这里按**亮度 + 低饱和**认出这段亮带（头发是棕的高饱和、脸是肤色更亮，都不满足），
    改成暗一档的脖子，再在下面压一行领口线，中间留 2px 豁口做"对襟 V"。

    颈窝的行号靠**眼睛**定位（chin = 眼睛底行 + 6）：六个人的头高不一样，
    写死 26 会把 m3（矮一头，top=19）画到帽子上。眼睛颜色是 eyes() 精确刷上去的，
    取它最稳。
    """
    p = im.load()
    W, H = im.size
    dk, lt = look["eye"]
    ey = [y for y in range(H) for x in range(W) if p[x, y][3] > 0 and p[x, y][:3] in (dk, lt)]
    if not ey:
        return 0
    chin = max(ey) + 6
    sp = _rowspan(p, max(0, chin - 4), 0, W - 1)
    if not sp:
        return 0
    cx = (sp[0] + sp[1]) // 2
    # 脖子＝压暗的肤色，不是原画里那种 238,193,156 的亮肉色（那样会横着一条粉带）。
    neck = [mix(c, cloth[0], 0.45) for c in ((148, 110, 92), (166, 126, 104), (184, 144, 118))]
    rim = [mix(c, (198, 194, 178), 0.6) for c in cloth]
    n = 0
    for y in range(chin, min(H, chin + 4)):
        for x in range(cx - 3, cx + 4):
            if not (0 <= x < W):
                continue
            q = p[x, y]
            if q[3] == 0:
                continue
            mx = max(q[:3])
            if mx < 58 or (mx - min(q[:3])) > 24 or mx > 168:
                continue                     # 描边 / 头发 / 脸高光：不是领子，别碰
            p[x, y] = _shade(neck, q) + (255,)
            n += 1
    if not n:
        return 0
    sp = _rowspan(p, min(H - 1, chin + 4), 0, W - 1)
    if sp:
        for x in range(sp[0], sp[1] + 1):
            if p[x, chin + 4][3] == 0 or x in (cx - 1, cx):
                continue                     # 中间 2px 是豁口（对襟的 V）
            p[x, chin + 4] = _shade(rim, p[x, chin + 4]) + (255,)
    return n


def redress(im, n4, cloth):
    """下摆镶边 / 裤 / 扎腿带 / 布鞋 / 对襟盘扣：成品 32×64 上按行 + 连通块重画。"""
    if not n4:
        return
    p = im.load()
    W, H = im.size
    band = 43                                        # 下摆镶边 43..44（2 行）
    hem = 45                                         # 下摆暗线 45..46
    hip = 47                                         # 47..48 是胯（还没分腿），之后按连通块
    pants = n4["pants"]
    up, sole = SHOE[n4.get("shoe", "cloth")]
    # 扎腿带＝2 行窄条，颜色**朝远离裤子的方向**走：
    #   裤子浅(1926 土黄)就压暗一档，裤子深(1976 藏青)就提亮一档。
    #   一律用"更暗"会在深裤子上糊成一片黑，还会把鞋区 y58..63 拉过 E9 的纯黑线。
    #   别用"衣料亮阶"做：那样会在两条腿上各拉出一条亮带，1× 下读成横条纹。
    base = pants[0]
    lum0 = base[0] * 0.299 + base[1] * 0.587 + base[2] * 0.114
    if lum0 < 58.0:
        wrap = [mix(base, (218, 212, 194), 0.34), mix(base, (206, 200, 184), 0.26)]
    else:
        wrap = [mix(base, (26, 24, 22), 0.38), mix(base, (38, 36, 32), 0.28)]

    # ① 下摆镶边：2 行亮一档的布条。这是"短褂到此为止"最强的读法——
    #    光靠裤子比衣服浅看不出来（1× 下 V 差 0.1 就没了），得有一条明确的横线。
    for y in (band, band + 1):
        sp = _rowspan(p, y, 0, W - 1)
        if not sp:
            continue
        for x in range(sp[0], sp[1] + 1):
            if _clothlike(p[x, y], cloth):
                p[x, y] = _shade([mix(c, (206, 202, 186), 0.5) for c in cloth], p[x, y]) + (255,)

    # ② 下摆下缘：2 行压暗，把直筒下摆"截断"成齐胯短褂。
    for y in (hem, hem + 1):
        sp = _rowspan(p, y, 0, W - 1)
        if not sp:
            continue
        for x in range(sp[0], sp[1] + 1):
            if _clothlike(p[x, y], cloth):
                p[x, y] = _shade([mix(c, (22, 20, 18), 0.55) for c in cloth], p[x, y]) + (255,)

    # ③ 胯部两行先刷成裤子色（这行还是连成一片的，分不出左右腿）。
    for y in (hip, hip + 1):
        sp = _rowspan(p, y, 0, W - 1)
        if not sp:
            continue
        for x in range(sp[0], sp[1] + 1):
            if _clothlike(p[x, y], cloth):
                p[x, y] = _shade(pants, p[x, y]) + (255,)

    # ④ 两条腿按连通块分开画。起点不能早于 49：47/48 行还是实心的胯，
    #    从那里扫会把两条腿连成一块（那样"鞋"就只剩后脚一双）。
    comps = []
    start = 49
    for s in (49, 51, 53, 55):
        comps = [c for c in _comps(im, s, H - 1) if c["x1"] - c["x0"] >= 3]
        if len(comps) >= 2:
            start = s
            break
    # 分腿之前那几行（胯）刚才是实心的，上一步按连通块刷不到，这里整段补成裤子色。
    for y in range(hip + 2, max(hip + 2, start)):
        sp = _rowspan(p, y, 0, W - 1)
        if not sp:
            continue
        for x in range(sp[0], sp[1] + 1):
            if _clothlike(p[x, y], cloth, 60):
                p[x, y] = _shade(pants, p[x, y]) + (255,)
    for c in comps:
        bot = c["y1"]
        shoe_top = bot - 3                           # 面 2 行 (bot-3, bot-2)
        sole_top = bot - 1                           # 底 2 行 (bot-1, bot)
        wrap_top = shoe_top - 2                      # 扎腿带 2 行，压在鞋口上方
        # 抬起的那条腿只有 6~9 行，再塞扎腿带就变成四道横条；小腿太短就不绑了
        # （一条腿上看得见就够读，见反馈「还做不到」）。
        use_wrap = wrap and n4.get("wrap") and (wrap_top - c["y0"] >= 4)
        for (x, y) in c["pts"]:
            q = p[x, y]
            if y >= sole_top:
                p[x, y] = _shade(sole, q) + (255,)
            elif y >= shoe_top:
                p[x, y] = _shade(up, q) + (255,)
            elif use_wrap and y >= wrap_top:
                p[x, y] = _shade(wrap, q) + (255,)
            else:
                p[x, y] = _shade(pants, q) + (255,)

    # ⑤ 对襟门襟 + 盘扣：中缝一列亮线当门襟，三点深色当盘扣。
    #    32px 下盘扣只能是一个 2×2 的点，做不出"盘"的花样（见反馈「还做不到」）。
    #    cx 只在胸口那 9 行里取**中位数**再一路画到底：逐行取中点会左右摆，
    #    1px 宽的线摆起来就是满胸噪点，读不出"门襟"。
    cxs = []
    for y in range(33, 42):
        sp = _rowspan(p, y, 0, W - 1)
        if sp and sp[1] - sp[0] >= 8:
            cxs.append((sp[0] + sp[1]) // 2)
    if cxs:
        cxs.sort()
        cx = cxs[len(cxs) // 2]
        for y in range(31, band):
            if _clothlike(p[cx, y], cloth):
                p[cx, y] = _shade([mix(c, (206, 202, 186), 0.55) for c in cloth],
                                  p[cx, y]) + (255,)
        # 盘扣每 4 行一颗、一颗 2 行：正好占满一个 2px 重复块，块与块之间留 2 行
        # 露出门襟亮线。写成 32/34/36/38/40 会把 10 行全涂黑，读成一条黑杠不是一列扣。
        for y in (32, 36, 40):
            for yy in (y, min(H - 1, y + 1)):
                for x in (cx - 1, cx):
                    if _clothlike(p[x, yy], cloth):
                        p[x, yy] = _shade([mix(c, (20, 18, 16), 0.6) for c in cloth],
                                          p[x, yy]) + (255,)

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