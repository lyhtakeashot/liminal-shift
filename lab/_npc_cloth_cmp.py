"""改前（lab/_shots/_npc_base）与改后（assets/npc）并排放大对照。

用法: python lab/_npc_cloth_cmp.py w1_a1_1926 w2_a1_1926 ...
  每张出一行「左=改前 右=改后」，绿底（棋盘底会把深色裤子和背景混成一片看不清），
  右侧标 y 行号，只画 20..63 这几行（衣服以下才是这轮改的地方）。
"""
import sys
import os

from PIL import Image, ImageDraw, ImageFont

Z = int(os.environ.get("Z", "12"))
Y0 = int(os.environ.get("Y0", "20"))
Y1 = int(os.environ.get("Y1", "64"))
BG = (96, 140, 96, 255)
OUT = os.environ.get("OUT", "lab/_shots/_npc_cmp.png")


def tile(im):
    w = 32 * Z
    h = (Y1 - Y0) * Z
    t = Image.new("RGBA", (w, h), BG)
    crop = im.crop((0, Y0, 32, Y1)).resize((w, h), Image.NEAREST)
    t.alpha_composite(crop)
    d = ImageDraw.Draw(t)
    for y in range(Y0, Y1, 4):
        d.line([(0, (y - Y0) * Z), (w, (y - Y0) * Z)], fill=(0, 0, 0, 90))
        d.text((1, (y - Y0) * Z), str(y), fill=(255, 255, 240, 255))
    for x in range(0, 33, 8):
        d.line([(x * Z, 0), (x * Z, h)], fill=(0, 0, 0, 40))
    return t


def main():
    names = sys.argv[1:]
    if not names:
        print("usage: cmp <name> ...")
        return
    tw, th = 32 * Z, (Y1 - Y0) * Z
    gap, cap = 8, 20
    W = tw * 2 + gap * 3
    H = (th + cap) * len(names) + gap
    out = Image.new("RGBA", (W, H), (30, 28, 26, 255))
    d = ImageDraw.Draw(out)
    for i, n in enumerate(names):
        y = gap + i * (th + cap)
        b = Image.open("lab/_shots/_npc_base/%s.png" % n).convert("RGBA")
        a = Image.open("assets/npc/%s.png" % n).convert("RGBA")
        out.alpha_composite(tile(b), (gap, y))
        out.alpha_composite(tile(a), (gap * 2 + tw, y))
        d.text((gap, y + th + 3), "BEFORE " + n, fill=(226, 222, 210, 255))
    out.convert("RGB").save(OUT)
    print("ok", OUT, W, H)


if __name__ == "__main__":
    main()