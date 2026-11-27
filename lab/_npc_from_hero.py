"""从主角侧身帧派生 6 个 NPC 贴图（保证与主角同一套像素画法/比例）。

做法：主角帧 9（侧身，面朝右）的 29 色按语义分组，逐组重映射到 NPC 的配色，
再按需要替换头部特征（头巾/白发/帽子）。不重画结构 ⇒ 头身比、明暗阶数、
描边风格与原画 100% 一致。

用法：
  python lab/_npc_from_hero.py            # 只写预览拼图
  python lab/_npc_from_hero.py --write    # 同时写 assets/npc/<id>.png
"""

import sys
import os

sys.stdout.reconfigure(encoding="utf-8")

from PIL import Image

SRC = r"美术资产/主角/Sprite-主角-Sheet.png"
BASE_FRAME = 9          # 第二行第一个：侧身、面朝右
OUT_PREVIEW = r"lab/_shots/_npc_variants.png"

# ---- 语义分组：源色 → (组名, 组内序号) ----
GROUPS = {
    "hair": [(75, 52, 21), (92, 69, 42), (112, 76, 49), (139, 114, 83),
             (176, 150, 119), (203, 184, 143), (225, 208, 172)],
    "skin": [(170, 113, 98), (185, 101, 91), (243, 165, 143), (255, 200, 155),
             (255, 237, 206)],
    "eye": [(76, 1, 15), (104, 20, 52), (215, 124, 164)],
    "dark": [(61, 61, 61), (75, 75, 75)],
    "light": [(102, 102, 102), (129, 129, 129), (154, 154, 154), (180, 180, 180),
              (205, 205, 203), (247, 247, 237)],
    "trim": [(190, 138, 3), (221, 165, 62), (251, 231, 118), (255, 225, 165)],
    "line": [(6, 15, 6), (47, 36, 22)],
}

LOOKUP = {}
for g, cols in GROUPS.items():
    for i, c in enumerate(cols):
        LOOKUP[c + (255,)] = (g, i)

# ---- 六个 NPC 的配色：每组给 (暗, 中, 亮) 三个锚点，组内按序号线性插值 ----
# hair 对 w1/w3 用作「头巾 / 白发」，对男性用作「短发 / 帽子」
NPCS = {
    # W1 农妇（1926）：灰头巾、深蓝棉袄、褐裙
    "w1": {
        "name": "W1 农妇 1926  灰头巾+深蓝棉袄",
        "hair": ((150, 146, 136), (200, 196, 186), (236, 233, 226)),
        "light": ((47, 61, 85), (70, 88, 112), (107, 128, 152)),
        "dark": ((44, 56, 74), (58, 70, 88)),
        "trim": ((120, 104, 74), (150, 132, 96), (176, 158, 118), (196, 180, 142)),
        "skin": ((186, 132, 106), (214, 160, 130), (236, 190, 160), (245, 210, 180), (250, 228, 200)),
        "eye": ((60, 40, 30), (90, 62, 46), (150, 116, 96)),
    },
    # W2 周家媳妇（1951）：黑发、靛紫夹袄、深红裙
    "w2": {
        "name": "W2 媳妇 1951  黑发+靛紫夹袄",
        "hair": ((38, 32, 34), (58, 48, 48), (86, 72, 70)),
        "light": ((88, 66, 96), (116, 90, 124), (150, 122, 156)),
        "dark": ((66, 34, 44), (86, 48, 58)),
        "trim": ((128, 104, 60), (156, 130, 78), (182, 158, 100), (204, 182, 128)),
        "skin": ((190, 136, 112), (216, 164, 136), (238, 194, 166), (246, 214, 186), (252, 232, 206)),
        "eye": ((52, 24, 20), (84, 40, 34), (144, 88, 84)),
    },
    # M1 农场主（1951 田边）：黑短发、土黄褂子、蓝裤
    "m1": {
        "name": "M1 农场主 1951  黑短发+土黄褂",
        "hair": ((34, 30, 26), (52, 44, 38), (76, 66, 56)),
        "light": ((120, 96, 56), (150, 124, 76), (180, 154, 100)),
        "dark": ((62, 74, 96), (82, 96, 120)),
        "trim": ((92, 88, 76), (120, 114, 98), (146, 140, 120), (170, 164, 146)),
        "skin": ((176, 126, 96), (204, 152, 118), (228, 180, 146), (240, 200, 168), (248, 222, 192)),
        "eye": ((44, 34, 26), (70, 54, 42), (128, 104, 86)),
    },
    # M2 沈家儿子（1951 田边）：深棕发、藏青上衣
    "m2": {
        "name": "M2 儿子 1951  深棕发+藏青上衣",
        "hair": ((48, 34, 24), (70, 52, 36), (98, 76, 54)),
        "light": ((52, 66, 88), (76, 92, 116), (108, 126, 150)),
        "dark": ((44, 44, 50), (62, 62, 68)),
        "trim": ((110, 100, 80), (136, 126, 102), (160, 150, 124), (182, 172, 146)),
        "skin": ((186, 138, 110), (212, 166, 136), (234, 192, 162), (244, 212, 184), (250, 230, 204)),
        "eye": ((40, 30, 24), (66, 50, 40), (120, 98, 82)),
    },
    # W3 老妇（2026 路口）：白发、深灰开衫、褐裙
    "w3": {
        "name": "W3 老妇 2026  白发+深灰开衫",
        "hair": ((176, 174, 170), (214, 212, 208), (242, 241, 238)),
        "light": ((78, 78, 82), (104, 104, 108), (134, 134, 138)),
        "dark": ((56, 48, 44), (74, 64, 58)),
        "trim": ((116, 108, 92), (142, 132, 112), (166, 156, 134), (188, 178, 156)),
        "skin": ((178, 134, 112), (204, 160, 138), (228, 188, 166), (240, 208, 188), (248, 228, 210)),
        "eye": ((56, 44, 38), (82, 66, 58), (136, 116, 106)),
    },
    # M3 老人（2026 路口）：花白短发、墨绿外套
    "m3": {
        "name": "M3 老人 2026  花白短发+墨绿外套",
        "hair": ((120, 118, 114), (164, 162, 158), (204, 202, 198)),
        "light": ((46, 62, 52), (68, 86, 74), (98, 118, 104)),
        "dark": ((40, 46, 42), (56, 62, 58)),
        "trim": ((104, 100, 88), (130, 126, 110), (154, 150, 132), (176, 172, 152)),
        "skin": ((176, 130, 108), (202, 156, 132), (226, 184, 160), (238, 204, 182), (246, 226, 206)),
        "eye": ((44, 36, 32), (70, 56, 48), (126, 108, 98)),
    },
}


def ramp(anchors, i, n):
    """把组内第 i 个（共 n 个）映射到 anchors 三锚点插值上。"""
    if len(anchors) == 2:
        anchors = (anchors[0], anchors[0], anchors[1])
    if n <= 1:
        return anchors[1]
    t = i / float(n - 1)
    if t <= 0.5:
        a, b, u = anchors[0], anchors[1], t / 0.5
    else:
        a, b, u = anchors[1], anchors[2], (t - 0.5) / 0.5
    return tuple(int(round(a[k] + (b[k] - a[k]) * u)) for k in range(3))


def make(rid, cfg):
    sheet = Image.open(SRC).convert("RGBA")
    frame = sheet.crop((BASE_FRAME * 32, 0, BASE_FRAME * 32 + 32, 32))
    out = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    for y in range(32):
        for x in range(32):
            p = frame.getpixel((x, y))
            if p[3] == 0:
                continue
            g = LOOKUP.get(p)
            if g is None:
                out.putpixel((x, y), p)
                continue
            name, i = g
            if name == "line":
                out.putpixel((x, y), p)          # 描边不动
                continue
            cols = GROUPS[name]
            # 头部区域（y<=12）里被分到「浅灰」的那些像素其实是脸部高光，
            # 不是衣服 —— 直接按衣服重映射会在脸上糊一块蓝/紫。
            if y <= 12 and name == "light":
                r, gg, b = ramp(cfg["skin"], len(cfg["skin"]) - 1, len(cfg["skin"]))
                out.putpixel((x, y), (r, gg, b, p[3]))
                continue
            if y <= 12 and name == "dark":
                r, gg, b = ramp(cfg["hair"], 0, len(GROUPS["hair"]))
                out.putpixel((x, y), (r, gg, b, p[3]))
                continue
            r, gg, b = ramp(cfg[name], i, len(cols))
            out.putpixel((x, y), (r, gg, b, p[3]))
    # 引擎约定：贴图默认朝左，facing=="right" 时才水平翻转（world_view._draw_npc）。
    # 主角帧 9 是朝右的，所以这里统一镜像一次。
    return out.transpose(Image.FLIP_LEFT_RIGHT)


def main(argv):
    write = "--write" in argv
    ids = [a for a in argv if a in NPCS] or list(NPCS.keys())
    imgs = {rid: make(rid, NPCS[rid]) for rid in ids}

    # 预览：主角 + 六个 NPC，6 倍放大、草绿底
    bg = (104, 116, 74)
    sheet = Image.open(SRC).convert("RGBA")
    hero = sheet.crop((BASE_FRAME * 32, 0, BASE_FRAME * 32 + 32, 32))
    cells = [("主角", hero)] + [(rid.upper(), imgs[rid]) for rid in ids]
    S, pad = 6, 12
    w = len(cells) * (32 * S + pad) + pad
    h = 32 * S + pad * 2
    prev = Image.new("RGB", (w, h), bg)
    for i, (_, im) in enumerate(cells):
        tile = Image.new("RGBA", (32 * S, 32 * S), bg + (255,))
        tile.alpha_composite(im.resize((32 * S, 32 * S), Image.NEAREST))
        prev.paste(tile.convert("RGB"), (pad + i * (32 * S + pad), pad))
    os.makedirs(os.path.dirname(OUT_PREVIEW), exist_ok=True)
    prev.save(OUT_PREVIEW)
    print("preview ->", OUT_PREVIEW, prev.size)

    if write:
        os.makedirs(r"assets/npc", exist_ok=True)
        for rid, im in imgs.items():
            p = r"assets/npc/%s.png" % rid
            im.save(p)
            n = sum(1 for q in im.getdata() if q[3] > 127)
            print("write", p, "opaque=", n)
    print("DONE", len(imgs))


if __name__ == "__main__":
    main(sys.argv[1:])