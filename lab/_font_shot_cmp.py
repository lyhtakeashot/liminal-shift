"""字体截图对比：把「改前/改后」同一块 HUD 区域裁出来放大并排，另外数墨量。

用法：python lab/_font_shot_cmp.py
输出：lab/_font_cmp_top.png / lab/_font_cmp_bottom.png / lab/_font_cmp_out.txt
（Windows 控制台 GBK，结论写文件再读）
"""
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAIRS = [
    ("before_mapfix", os.path.join(ROOT, "docs", "_mapfix_shots", "a4_market_gate.png")),
    ("after_a1", os.path.join(ROOT, "_mdtest", "font_shots", "hud_inspect_a1.png")),
    ("after_a5", os.path.join(ROOT, "_mdtest", "font_shots", "hud_inspect_a5.png")),
]

# 顶部条里的「空间轴 · SPACE」（居中，20px 字）
TOP_BOX = (440, 0, 840, 40)
# 底部条
BOTTOM_BOX = (300, 660, 980, 720)


def luma(px):
    return 0.299 * px[0] + 0.587 * px[1] + 0.114 * px[2]


def ink_count(img, box, threshold=110):
    crop = img.crop(box).convert("RGB")
    n = 0
    for p in crop.getdata():
        if luma(p) > threshold:
            n += 1
    return n


def main():
    lines = []
    tops = []
    bottoms = []
    for tag, path in PAIRS:
        if not os.path.exists(path):
            lines.append("%-14s MISSING %s" % (tag, path))
            continue
        img = Image.open(path).convert("RGB")
        lines.append("%-14s size=%s" % (tag, img.size))
        t = ink_count(img, TOP_BOX)
        b = ink_count(img, BOTTOM_BOX)
        lines.append("  top   ink(空间轴·SPACE, luma>110) = %d px / %d" % (t, (TOP_BOX[2] - TOP_BOX[0]) * (TOP_BOX[3] - TOP_BOX[1])))
        lines.append("  bottom ink(luma>110) = %d px" % b)
        tops.append((tag, img.crop(TOP_BOX).resize(((TOP_BOX[2] - TOP_BOX[0]) * 3, (TOP_BOX[3] - TOP_BOX[1]) * 3), Image.NEAREST)))
        bottoms.append((tag, img.crop(BOTTOM_BOX).resize(((BOTTOM_BOX[2] - BOTTOM_BOX[0]) * 2, (BOTTOM_BOX[3] - BOTTOM_BOX[1]) * 2), Image.NEAREST)))

    def stack(items, out):
        w = max(i.width for _, i in items)
        h = sum(i.height for _, i in items) + 8 * len(items)
        canvas = Image.new("RGB", (w, h), (20, 20, 20))
        y = 0
        for _, item in items:
            canvas.paste(item, (0, y))
            y += item.height + 8
        canvas.save(out)
        lines.append("WROTE %s %s" % (out, canvas.size))

    if tops:
        stack(tops, os.path.join(ROOT, "lab", "_font_cmp_top.png"))
    if bottoms:
        stack(bottoms, os.path.join(ROOT, "lab", "_font_cmp_bottom.png"))

    body = "\n".join(lines)
    open(os.path.join(ROOT, "lab", "_font_cmp_out.txt"), "w", encoding="utf-8").write(body)
    print("WROTE lab/_font_cmp_out.txt")


if __name__ == "__main__":
    main()