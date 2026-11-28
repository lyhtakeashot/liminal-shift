# 用主角 sheet（32×32，1 格见方）派生出 6 个 NPC 的 32×32 立绘。
# 做法：同一副骨架 + 按区域（肤色/头发/衣服）+ 按明度（3 阶）重上色，男性另加帽子与宽肩。
# 输出：assets/npc/<id>.png（游戏里 _draw_npc 直接读这个路径，不用改代码）
import os
import sys
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")

SRC = r"美术资产/主角/Sprite-主角-Sheet.png"
OUT = r"assets/npc_raw/recolor"
RAW = r"assets/npc_raw/_ref"

# id: (肤色, 头发三阶(暗/中/亮), 衣服三阶(暗/中/亮), 帽色或 None, 加宽肩?)
CHARS = {
    # 1926 坝上：灰头巾老妇人，蓝棉袄，补丁
    "w1": ((222, 190, 160), ((120, 122, 124), (168, 170, 172), (205, 207, 208)),
           ((40, 48, 62), (58, 70, 92), (84, 98, 122)), (150, 152, 154), 0),
    # 1926 年轻妇人：黑发，靛蓝褂子
    "w2": ((238, 200, 172), ((28, 26, 26), (54, 50, 50), (88, 82, 80)),
           ((38, 42, 60), (56, 62, 88), (82, 90, 118)), None, 0),
    # 1951 老年男：灰短发，深灰棉袄，毡帽
    "m1": ((214, 178, 148), ((112, 110, 106), (152, 150, 146), (188, 186, 182)),
           ((48, 46, 44), (74, 72, 70), (104, 102, 100)), (72, 68, 64), 1),
    # 1951 中年男：棕发，土褐褂子，草帽边
    "m2": ((206, 168, 136), ((58, 40, 24), (92, 66, 40), (128, 96, 60)),
           ((62, 50, 36), (94, 76, 54), (128, 104, 74)), (150, 132, 96), 1),
    # 2026 年轻女：浅棕发，芥黄外套
    "w3": ((244, 206, 180), ((104, 74, 44), (150, 110, 68), (190, 150, 104)),
           ((120, 92, 40), (168, 134, 62), (206, 172, 94)), None, 0),
    # 2026 年轻男：黑发，军绿外套，棒球帽
    "m3": ((226, 186, 156), ((24, 24, 26), (46, 46, 50), (74, 74, 78)),
           ((44, 54, 44), (66, 80, 64), (92, 110, 88)), (60, 62, 66), 1),
}


def is_skin(p):
    r, g, b = p[:3]
    return r >= 200 and r - b >= 35 and g >= 140


def is_eye(p):
    """瞳孔：(104,20,52) 这种深洋红，整张脸只有 2 个像素，丢了脸就死了。"""
    r, g, b = p[:3]
    return 55 <= r <= 170 and r > g * 1.5 and b > g


def is_white(p):
    r, g, b = p[:3]
    return r >= 240 and g >= 240 and b >= 225


def lum(p):
    return 0.299 * p[0] + 0.587 * p[1] + 0.114 * p[2]


def shade(ramp, p):
    """按原图明度落到三阶里的一档。"""
    L = lum(p)
    if L < 62:
        return ramp[0]
    if L < 120:
        return ramp[1] if L < 96 else ramp[1]
    return ramp[2]


def build(cid, spec, base):
    skin, hair, cloth, hat, broad = spec
    im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    src = base.load()
    dst = im.load()
    outline = tuple(max(0, int(c * 0.55)) for c in cloth[0])
    for y in range(32):
        for x in range(32):
            p = src[x, y]
            if p[3] == 0:
                continue
            if lum(p) < 40 and not is_skin(p):
                dst[x, y] = outline + (255,)  # 描边
                continue
            if is_eye(p):
                dst[x, y] = (28, 16, 18, 255)  # 瞳孔固定近黑，不参与换色
                continue
            if is_white(p) and y <= 12:
                dst[x, y] = (250, 250, 245, 255)  # 眼白/高光
                continue
            if is_skin(p):
                # 肤色按原明度微调，保住腮红/阴影的层次
                k = 0.86 + 0.14 * (lum(p) / 255.0) * 2.0
                k = min(1.12, max(0.80, k))
                dst[x, y] = tuple(min(255, int(c * k)) for c in skin) + (255,)
                continue
            ramp = hair if y <= 12 else cloth
            dst[x, y] = shade(ramp, p) + (255,)

    if hat is not None:
        # 帽子/头巾：只把头顶 3 行压成帽色（不扩形状——之前那版外扩帽檐把头做成了圆顶，更糟）
        for y in range(0, 3):
            for x in range(32):
                q = dst[x, y]
                if q[3] == 0 or q[:3] == outline or is_skin(q):
                    continue
                dst[x, y] = tuple(int(c * (0.78 + 0.10 * y)) for c in hat) + (255,)

    if broad:
        # 男性加宽肩：第 15~18 行左右各补 1px（颜色取本行最外一像素）
        for y in range(15, 19):
            xs = [x for x in range(32) if dst[x, y][3] != 0]
            if not xs:
                continue
            x0, x1 = min(xs), max(xs)
            for x, srcx in ((x0 - 1, x0), (x1 + 1, x1)):
                if 0 <= x < 32:
                    q = dst[srcx, y]
                    if q[3] != 0:
                        dst[x, y] = q
    return im


def main():
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(RAW, exist_ok=True)
    sheet = Image.open(SRC).convert("RGBA")
    base = sheet.crop((0, 0, 32, 32))
    made = []
    for cid, spec in CHARS.items():
        im = build(cid, spec, base)
        p = os.path.join(OUT, cid + ".png")
        im.save(p)
        made.append((cid, im))
        op = sum(1 for q in im.getdata() if q[3] != 0)
        print(f"{cid}: {p} opaque={op}")

    # 预览：主角 + 六人，8 倍放大，浅灰底
    S = 8
    order = [("hero", base)] + made
    W = 32 * S * len(order)
    prev = Image.new("RGBA", (W, 32 * S), (232, 228, 220, 255))
    for i, (name, im) in enumerate(order):
        big = im.resize((32 * S, 32 * S), Image.NEAREST)
        prev.alpha_composite(big, (i * 32 * S, 0))
    prev.save(os.path.join(RAW, "npc_sheet_recolor_8x.png"))
    print("preview ->", os.path.join(RAW, "npc_sheet_recolor_8x.png"), prev.size)


if __name__ == "__main__":
    main()