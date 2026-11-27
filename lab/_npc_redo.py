# -*- coding: utf-8 -*-
"""NPC 重做 v2：16×32 逻辑画布逐格手绘 → 最近邻 ×2 → 32×64。

v1 的问题：头/身子都是矩形，读成"方块人"。
v2 改成椭圆剖面 —— 头是椭圆、肩腰有收放、腿是两根胶囊，明暗按"光从左上"分三阶。
粒度与主角一致（主角是 32×32 原画整帧 ×2，视觉格 2×2），所以这里画 16×32 再放大 2 倍。
不挪用主角任何像素。

用法：python lab/_npc_redo.py [--write]
"""
import math
import sys
from PIL import Image

W, H = 16, 32
OUT_W, OUT_H = 32, 64


class C:
    def __init__(self):
        self.im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        self.p = self.im.load()
        self.tag = {}          # (x,y) -> 材质名，供明暗处理

    def put(self, x, y, c, tag=None):
        if 0 <= x < W and 0 <= y < H:
            self.p[x, y] = (c[0], c[1], c[2], 255)
            if tag:
                self.tag[(x, y)] = tag

    def get(self, x, y):
        if 0 <= x < W and 0 <= y < H:
            return self.p[x, y]
        return (0, 0, 0, 0)


def ellipse_rows(cy, ry, cx, rx):
    """返回 [(y, x0, x1)]，一个椭圆逐行的跨度。"""
    out = []
    for y in range(int(round(cy - ry)), int(round(cy + ry)) + 1):
        dy = (y - cy) / max(0.001, ry)
        k = 1.0 - dy * dy
        if k <= 0:
            continue
        dx = rx * math.sqrt(k)
        out.append((y, int(round(cx - dx)), int(round(cx + dx))))
    return out


def span(c, y, x0, x1, col, tag=None):
    for x in range(x0, x1 + 1):
        c.put(x, y, col, tag)


def shade(c, ramp, tag, light_side="left"):
    """平涂 + 只压右下：上/左边缘提亮，下/右边缘压暗，中间保持本色。"""
    pts = [k for k, v in c.tag.items() if v == tag]
    if not pts:
        return
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x0, x1 = min(xs), max(xs)
    y0, y1 = min(ys), max(ys)
    for x, y in pts:
        if y >= y1 or x >= x1:
            c.put(x, y, ramp[0], tag)
        elif y == y0 or x == x0:
            c.put(x, y, ramp[2], tag)
        else:
            c.put(x, y, ramp[1], tag)


def outline(im, col=(26, 22, 18)):
    p = im.load()
    add = []
    for y in range(H):
        for x in range(W):
            if p[x, y][3] != 0:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < W and 0 <= ny < H and p[nx, ny][3] > 0:
                    add.append((x, y))
                    break
    for x, y in add:
        p[x, y] = (col[0], col[1], col[2], 255)


# ------------------------------------------------------------------ 身体
def build_body(c, s):
    """腿 → 脚 → 躯干 → 臂。肩宽、腰收、腿长一点，别让头吃掉身子。"""
    top, legc, shoe = s["top"], s["legc"], s["shoe"]
    kind = s["leg"]

    if kind == "robe":
        for y in range(21, 29):
            w = 4 + (y - 21) // 3
            span(c, y, 8 - w, 7 + w, legc[1], "leg")
        span(c, 29, 4, 11, legc[1], "leg")
    else:
        for y in range(23, 30):
            span(c, y, 4, 11, legc[1], "leg")
        for y in range(24, 30):
            c.put(8, y, legc[0], "leg")       # 中缝
    span(c, 30, 3, 7, shoe[1], "shoe")
    span(c, 31, 3, 7, shoe[1], "shoe")
    span(c, 30, 8, 12, shoe[1], "shoe")
    span(c, 31, 8, 12, shoe[1], "shoe")
    c.put(8, 30, shoe[0], "shoe")
    c.put(8, 31, shoe[0], "shoe")

    # 躯干：肩 3..12 → 腰 4..11 → 胯 4..11
    for y in range(12, 23):
        if y <= 15:
            x0, x1 = 3, 12
        elif y <= 20:
            x0, x1 = 4, 11
        else:
            x0, x1 = 4, 11
        span(c, y, x0, x1, top[1], "top")
    span(c, 12, 4, 11, top[2], "top")            # 肩线高光
    span(c, 13, 5, 10, top[1], "top")

    # 臂：贴在两侧，比躯干暗
    pose = s["pose"]
    for y in range(14, 21):
        c.put(2, y, top[1], "armL")
        c.put(3, y, top[0], "armL")          # 与躯干的深缝
        c.put(12, y, top[0], "armR")
        c.put(13, y, top[1], "armR")
    if pose == "folded":
        span(c, 19, 5, 10, top[0], "armL")
        span(c, 20, 5, 10, top[0], "armL")
    else:
        c.put(2, 21, s["skin"][1], "hand")
        c.put(3, 21, s["skin"][1], "hand")
        c.put(12, 21, s["skin"][0], "hand")
        c.put(13, 21, s["skin"][0], "hand")

    # 门襟 / 扣子（拉开材质层次）
    if s["ts"] == "coat":
        for y in range(13, 22):
            c.put(7, y, top[0], "top")
        for y in (15, 18):
            c.put(8, y, top[2], "top")
    elif s["ts"] == "jacket":
        span(c, 21, 4, 11, top[0], "top")
        c.put(7, 14, top[2], "top")
        c.put(7, 16, top[2], "top")

    if s.get("apron"):
        ap = s["apron"]
        for y in range(18, 25):
            span(c, y, 6, 9, ap[1], "apron")
        span(c, 17, 6, 9, ap[2], "apron")


def build_head(c, s):
    skin, hair = s["skin"], s["hair"]
    style, hat = s["ha"], s.get("hat")

    # 脸：椭圆 中心(7.5, 6.2) rx3.9 ry5.0 → y1..11, x4..11
    for y, x0, x1 in ellipse_rows(6.2, 4.9, 7.5, 3.6):
        span(c, y, x0, x1, skin[1], "skin")
    span(c, 10, 6, 9, skin[0], "skin")

    def cap(dy=0.0, ry=5.6, rx=4.3, bottom=3):
        for y, x0, x1 in ellipse_rows(6.2 - dy, ry, 7.5, rx):
            if y <= bottom:
                span(c, y, x0, x1, hair[1], "hair")
        span(c, bottom + 1, 5, 10, hair[1], "hair")   # 刘海

    if style == "scarf":
        cap(bottom=3)
        for y in range(3, 13):
            c.put(4, y, hair[1], "hair")
            c.put(11, y, hair[0], "hair")
        span(c, 12, 4, 5, hair[0], "hair")
        span(c, 13, 4, 4, hair[0], "hair")
        c.put(11, 12, hair[0], "hair")
    elif style == "bun":
        cap(bottom=3)
        for y in range(3, 9):
            c.put(4, y, hair[1], "hair")
            c.put(11, y, hair[0], "hair")
        span(c, 0, 10, 12, hair[1], "hair")
        c.put(13, 1, hair[0], "hair")
        c.put(9, 0, hair[2], "hair")
    elif style == "cropped":
        cap(bottom=2, ry=5.2)
        for y in range(2, 6):
            c.put(4, y, hair[0], "hair")
            c.put(11, y, hair[0], "hair")
    elif style == "white_long":
        cap(bottom=4)
        for y in range(4, 12):
            c.put(4, y, hair[1], "hair")
            c.put(11, y, hair[0], "hair")
        span(c, 12, 4, 5, hair[1], "hair")
    elif style == "white_short":
        cap(bottom=3)
        for y in range(3, 7):
            c.put(4, y, hair[1], "hair")
            c.put(11, y, hair[0], "hair")

    if hat == "straw":
        span(c, 2, 1, 14, (198, 172, 116), "hat")
        span(c, 3, 2, 13, (168, 144, 92), "hat")
        for y in (0, 1):
            span(c, y, 5, 10, (206, 180, 126), "hat")
        span(c, 1, 5, 10, (148, 124, 76), "hat")

    # 五官
    c.put(6, 5, hair[0])
    c.put(9, 5, hair[0])
    for ex in (5, 9):
        c.put(ex, 6, (250, 246, 240))
        c.put(ex + 1, 6, (118, 60, 72))
        c.put(ex, 7, (236, 230, 224))
        c.put(ex + 1, 7, (148, 86, 94))
    c.put(7, 9, (176, 112, 100))
    c.put(7, 8, (196, 140, 124))

    if s.get("beard"):
        b = s["beard"]
        for y in range(9, 13):
            span(c, y, 5, 10, b[1], "beard")
        span(c, 13, 6, 9, b[1], "beard")
        span(c, 12, 7, 8, b[0], "beard")

    if s.get("cane"):
        for y in range(13, 32):
            c.put(13, y, (128, 96, 62), "cane")
        c.put(12, 12, (150, 116, 78), "cane")


def build(cid):
    s = SPEC[cid]
    c = C()
    build_body(c, s)
    build_head(c, s)
    shade(c, s["top"], "top", "left")
    shade(c, s["legc"], "leg", "left")
    shade(c, s["shoe"], "shoe", "left")
    shade(c, s["hair"], "hair", "left")
    if s.get("apron"):
        shade(c, s["apron"], "apron", "left")
    if s.get("beard"):
        shade(c, s["beard"], "beard", "left")
    outline(c.im)
    return c.im.resize((OUT_W, OUT_H), Image.NEAREST)


SKIN_W = [(206, 160, 136), (232, 184, 156), (248, 210, 184)]
SKIN_M = [(192, 150, 124), (218, 170, 142), (238, 196, 168)]

SPEC = {
    "w1": dict(skin=SKIN_W, hair=[(78, 76, 72), (114, 112, 106), (152, 150, 142)],
               ha="scarf", top=[(40, 52, 80), (58, 74, 106), (82, 100, 134)],
               ts="coat", leg="wide", legc=[(72, 68, 60), (98, 94, 84), (124, 120, 110)],
               shoe=[(34, 30, 26), (54, 48, 42), (74, 68, 60)], pose="folded"),
    "w2": dict(skin=SKIN_W, hair=[(34, 28, 34), (54, 46, 54), (80, 70, 78)],
               ha="bun", top=[(62, 58, 92), (88, 82, 124), (116, 110, 152)],
               ts="jacket", leg="straight", legc=[(66, 62, 74), (92, 88, 100), (116, 112, 124)],
               shoe=[(34, 30, 26), (54, 48, 42), (74, 68, 60)], pose="down",
               apron=[(176, 174, 164), (212, 210, 200), (236, 234, 226)]),
    "m1": dict(skin=SKIN_M, hair=[(36, 28, 20), (58, 46, 32), (84, 68, 48)],
               ha="cropped", top=[(120, 98, 58), (152, 126, 78), (180, 156, 104)],
               ts="jacket", leg="wide", legc=[(60, 56, 48), (86, 82, 72), (110, 106, 96)],
               shoe=[(40, 34, 26), (62, 54, 42), (84, 74, 58)], pose="hold"),
    "m2": dict(skin=SKIN_M, hair=[(146, 144, 138), (184, 182, 176), (218, 216, 208)],
               ha="white_short", top=[(92, 92, 90), (124, 124, 122), (154, 154, 150)],
               ts="robe", leg="robe", legc=[(76, 76, 74), (104, 104, 102), (132, 132, 128)],
               shoe=[(34, 30, 26), (54, 48, 42), (74, 68, 60)], pose="hold",
               beard=[(156, 154, 148), (192, 190, 184), (222, 220, 214)], cane=True),
    "w3": dict(skin=SKIN_W, hair=[(192, 190, 184), (218, 216, 210), (240, 238, 232)],
               ha="white_long", top=[(54, 74, 68), (80, 104, 96), (108, 134, 124)],
               ts="jacket", leg="straight", legc=[(52, 54, 52), (76, 78, 76), (100, 102, 98)],
               shoe=[(34, 30, 26), (54, 48, 42), (74, 68, 60)], pose="folded"),
    "m3": dict(skin=SKIN_M, hair=[(116, 114, 108), (152, 150, 142), (186, 184, 176)],
               ha="cropped", top=[(48, 70, 50), (72, 98, 72), (98, 126, 96)],
               ts="jacket", leg="straight", legc=[(56, 54, 48), (82, 80, 72), (106, 104, 94)],
               shoe=[(40, 34, 26), (62, 54, 42), (84, 74, 58)], pose="hold",
               hat="straw"),
}


def main():
    write = "--write" in sys.argv
    tiles = []
    for cid in SPEC:
        im = build(cid)
        if write:
            im.save(f"assets/npc/{cid}.png")
        tiles.append(im)
    hero = Image.open("美术资产/主角/Sprite-主角-Sheet-64.png").convert("RGBA")
    sheet = Image.new("RGBA", (40 + len(tiles) * 40, 80), (46, 44, 40, 255))
    sheet.alpha_composite(hero.crop((0, 0, 32, 64)), (4, 8))
    for i, t in enumerate(tiles):
        sheet.alpha_composite(t, (44 + i * 40, 8))
    sheet.resize((sheet.width * 5, sheet.height * 5), Image.NEAREST).save("lab/_shots/_redo_sheet.png")
    print("ok", "written" if write else "preview")


if __name__ == "__main__":
    main()