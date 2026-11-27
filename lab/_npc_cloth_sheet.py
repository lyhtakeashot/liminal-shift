"""12 张 6×2 拼图，绿底（游戏里也是绿地，棋盘底会把深色裤子和背景糊成一片）。

用法: python lab/_n4_sheet.py [z] [out]
"""
import sys

from PIL import Image, ImageDraw, ImageFont

ORDER = ["w1_a1_1926", "w2_a1_1926",
         "w1_a2_1951", "w2_a2_1951", "m1_a2_1951", "m2_a2_1951",
         "w1_a3_1976", "w2_a3_1976",
         "m1_a4_2001", "m2_a4_2001",
         "w3_a5_2026", "m3_a5_2026"]


def main():
    z = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    out_path = sys.argv[2] if len(sys.argv) > 2 else "lab/_shots/_n4_sheet.png"
    tw, th = 32 * z, 64 * z
    pad, gap, cap = 10, 8, 20
    cols, rows = 6, 2
    W = pad * 2 + cols * tw + (cols - 1) * gap
    H = pad * 2 + rows * (th + cap) + (rows - 1) * gap
    out = Image.new("RGBA", (W, H), (86, 128, 86, 255))
    dr = ImageDraw.Draw(out)
    try:
        font = ImageFont.load_default(size=15)
    except Exception:
        font = ImageFont.load_default()
    for i, n in enumerate(ORDER):
        x = pad + (i % cols) * (tw + gap)
        y = pad + (i // cols) * (th + cap + gap)
        im = Image.open("assets/npc/%s.png" % n).convert("RGBA")
        out.alpha_composite(im.resize((tw, th), Image.NEAREST), (x, y))
        dr.rectangle([x, y, x + tw - 1, y + th - 1], outline=(40, 60, 40, 255))
        for gy in range(8, 64, 8):
            dr.line([(x, y + gy * z), (x + tw, y + gy * z)], fill=(30, 50, 30, 60))
        dr.text((x, y + th + 2), n, fill=(240, 236, 222, 255), font=font)
    out.convert("RGB").save(out_path)
    print("ok", out_path, W, H)


if __name__ == "__main__":
    main()