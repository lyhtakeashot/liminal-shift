"""生成路标（4 款 32×64 木牌）与石坝挡水墙瓦（32×64 可平铺）。

规则（任务书 2026-11-28）：
- 像素画：平色块 + 1px 深描边 + 2~3 阶明暗；禁渐变、禁抗锯齿。
- 配色贴本作地面/建筑：低饱和土黄/深褐；亮度不拉大。

跑法：python lab/_mk_signs.py
产物：assets/village/scene/sign_a..d.png、dam_wall.png
预览：lab/_shots/signprops_preview.png
"""
import os
import random
from PIL import Image, ImageDraw

OUT = "assets/village/scene"
PREVIEW = "lab/_shots/signprops_preview.png"
W, H = 32, 64

# ---------- 木牌调色板（HSV 饱和度 0.25~0.39，远低于高饱和木色） ----------
OUTLINE = (40, 32, 22, 255)      # 描边（近黑褐）
BOARD = (146, 124, 90, 255)      # 牌面土黄
BOARD_LT = (162, 140, 105, 255)  # 牌面亮阶
BOARD_DK = (118, 99, 72, 255)    # 牌面暗阶
POST = (96, 82, 60, 255)         # 立柱
POST_LT = (112, 96, 72, 255)
POST_DK = (72, 61, 44, 255)
NAIL = (52, 45, 34, 255)         # 铁钉
CARVE = (58, 47, 33, 255)        # 刻痕
CREAM = (176, 162, 132, 255)     # 褪色白漆
CREAM_DK = (150, 137, 110, 255)

# ---------- 石坝调色板（灰褐石，饱和度 0.17~0.33） ----------
MORTAR = (77, 73, 63, 255)
STONE = (124, 119, 103, 255)
STONE_LT = (140, 134, 116, 255)
STONE_DK = (105, 100, 86, 255)
STONE_DK2 = (94, 90, 78, 255)
MOSS = (94, 98, 66, 255)
MOSS_DK = (82, 88, 58, 255)


def new() -> tuple[Image.Image, ImageDraw.ImageDraw]:
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def rect(d, x0, y0, x1, y1, c):
    """包含端点。"""
    d.rectangle([x0, y0, x1, y1], fill=c)


def draw_post(d, top: int) -> None:
    """立柱：1px 描边 + 左亮右暗两阶。top = 牌面下沿。"""
    rect(d, 13, top - 2, 18, 63, OUTLINE)
    rect(d, 14, top - 2, 17, 62, POST_DK)
    rect(d, 14, top - 2, 15, 62, POST_LT)
    rect(d, 16, top - 2, 16, 62, POST)
    rect(d, 17, top - 2, 17, 62, POST_DK)
    # 柱脚一小片暗影（1px，半透明），让柱子不悬空
    rect(d, 12, 63, 19, 63, (0, 0, 0, 70))


def nail(d, x, y):
    rect(d, x, y, x + 1, y + 1, NAIL)
    d.point((x, y), fill=(120, 106, 82, 255))


def plank_grain(d, x0, x1, ys):
    """牌面木纹：1px 短刻线，深色。"""
    for y, a, b in ys:
        rect(d, x0 + a, y, x0 + b, y, CARVE)


# ================= 路标 A：横牌 + 右向刻箭头 =================
def sign_a() -> Image.Image:
    im, d = new()
    draw_post(d, 24)
    rect(d, 2, 4, 29, 23, OUTLINE)
    rect(d, 3, 5, 28, 22, BOARD)
    rect(d, 3, 5, 28, 5, BOARD_LT)
    rect(d, 3, 22, 28, 22, BOARD_DK)
    plank_grain(d, 3, 28, [(20, 20, 25)])
    # 右向箭头刻痕：横杆 + 1px 斜头（像素画不用抗锯齿斜线）
    rect(d, 7, 14, 18, 14, CARVE)
    for (px, py) in [(17, 12), (18, 13), (19, 14), (18, 15), (17, 16)]:
        d.point((px, py), fill=CARVE)
    nail(d, 5, 7)
    nail(d, 25, 7)
    nail(d, 5, 20)
    nail(d, 25, 20)
    return im


# ================= 路标 B：箭头形牌（右尖） =================
def sign_b() -> Image.Image:
    im, d = new()
    draw_post(d, 21)
    outer = [(2, 7), (21, 7), (30, 14), (21, 21), (2, 21)]
    d.polygon(outer, fill=OUTLINE)
    inner = [(3, 8), (20, 8), (28, 14), (20, 20), (3, 20)]
    d.polygon(inner, fill=BOARD)
    rect(d, 3, 8, 20, 8, BOARD_LT)
    rect(d, 3, 20, 20, 20, BOARD_DK)
    # 箭头刻痕：横杆 + 右向箭头
    rect(d, 7, 14, 17, 14, CARVE)
    for (px, py) in [(16, 12), (17, 13), (18, 14), (17, 15), (16, 16)]:
        d.point((px, py), fill=CARVE)
    nail(d, 5, 9)
    nail(d, 5, 19)
    return im


# ================= 路标 C：上下双板 =================
def sign_c() -> Image.Image:
    im, d = new()
    draw_post(d, 26)
    # 上板
    rect(d, 4, 4, 27, 13, OUTLINE)
    rect(d, 5, 5, 26, 12, BOARD)
    rect(d, 5, 5, 26, 5, BOARD_LT)
    rect(d, 5, 12, 26, 12, BOARD_DK)
    # 下板
    rect(d, 4, 17, 27, 26, OUTLINE)
    rect(d, 5, 18, 26, 25, BOARD)
    rect(d, 5, 18, 26, 18, BOARD_LT)
    rect(d, 5, 25, 26, 25, BOARD_DK)
    # 上板：三道竖刻痕（像简写的里程）
    for x in (10, 16, 22):
        rect(d, x, 8, x, 10, CARVE)
    # 下板：横刻线 + 一个点
    rect(d, 9, 21, 19, 21, CARVE)
    rect(d, 22, 20, 22, 22, CARVE)
    nail(d, 6, 6)
    nail(d, 25, 6)
    nail(d, 6, 19)
    nail(d, 25, 19)
    return im


# ================= 路标 D：八角牌 + 褪色白漆带 =================
def sign_d() -> Image.Image:
    im, d = new()
    draw_post(d, 24)
    outer = [(7, 4), (24, 4), (28, 8), (28, 19), (24, 23), (7, 23), (3, 19), (3, 8)]
    d.polygon(outer, fill=OUTLINE)
    inner = [(7, 5), (24, 5), (27, 8), (27, 19), (24, 22), (7, 22), (4, 19), (4, 8)]
    d.polygon(inner, fill=BOARD)
    rect(d, 7, 5, 24, 5, BOARD_LT)
    rect(d, 7, 22, 24, 22, BOARD_DK)
    # 白漆带（褪色，低饱和）
    rect(d, 6, 10, 25, 15, CREAM)
    rect(d, 6, 15, 25, 15, CREAM_DK)
    # 十字刻记
    rect(d, 15, 10, 15, 15, CARVE)
    rect(d, 11, 12, 20, 12, CARVE)
    nail(d, 9, 7)
    nail(d, 22, 7)
    nail(d, 9, 20)
    nail(d, 22, 20)
    return im


# ================= 石坝挡水墙瓦 32×64（可平铺） =================
def dam_wall() -> Image.Image:
    im, d = new()
    rnd = random.Random(20261128)
    courses = [
        [(0, 14), (17, 31)],          # 上砌层：竖缝 15..16
        [(0, 6), (9, 22), (25, 31)],  # 下砌层：竖缝 7..8 / 23..24（错缝）
    ]
    for ci, stones in enumerate(courses):
        y0 = ci * 32
        y1 = y0 + 29
        # 水平灰缝 2px
        rect(d, 0, y0 + 30, 31, y0 + 31, MORTAR)
        for x0, x1 in stones:
            rect(d, x0, y0, x1, y1, STONE)
            # 3 阶明暗：顶 2 亮 / 底 3 暗 / 左右各 1px
            rect(d, x0, y0, x1, y0 + 1, STONE_LT)
            rect(d, x0, y1 - 2, x1, y1, STONE_DK)
            rect(d, x0, y0, x0, y1, STONE_LT)
            rect(d, x1, y0, x1, y1, STONE_DK)
            # 每块石头里几点深色石斑（平色块，不是渐变）
            for _ in range(7):
                px = rnd.randint(x0 + 2, max(x0 + 2, x1 - 2))
                py = rnd.randint(y0 + 3, max(y0 + 3, y1 - 4))
                d.point((px, py), fill=STONE_DK2)
            for _ in range(3):
                px = rnd.randint(x0 + 2, max(x0 + 2, x1 - 2))
                py = rnd.randint(y0 + 4, max(y0 + 4, y1 - 5))
                d.point((px, py), fill=STONE_LT)
        # 竖缝
        if ci == 0:
            rect(d, 15, y0, 16, y0 + 31, MORTAR)
        else:
            rect(d, 7, y0, 8, y0 + 31, MORTAR)
            rect(d, 23, y0, 24, y0 + 31, MORTAR)
    # 青苔：只长在灰缝和石头下沿，稀疏
    for (x, y) in [(2, 31), (16, 30), (8, 62), (24, 63), (11, 30), (29, 61)]:
        d.point((x, y), fill=MOSS)
    for (x, y) in [(5, 61), (20, 31), (27, 62)]:
        d.point((x, y), fill=MOSS_DK)
    return im


def strip_alpha(im: Image.Image) -> Image.Image:
    """全不透明就去掉 alpha 通道（和现有 32px 瓦一致，避免多余通道）。"""
    if im.getextrema()[3] == (255, 255):
        return im.convert("RGB")
    return im


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    os.makedirs("lab/_shots", exist_ok=True)
    imgs = {
        "sign_a.png": sign_a(),
        "sign_b.png": sign_b(),
        "sign_c.png": sign_c(),
        "sign_d.png": sign_d(),
        "dam_wall.png": dam_wall(),
    }
    for name, im in imgs.items():
        p = os.path.join(OUT, name)
        strip_alpha(im).save(p, optimize=True)
        print("WROTE", p, im.size, strip_alpha(im).mode)

    # 预览：地面色底 + 4 张路标 1:1 + 坝瓦 8×2 平铺（256×128），整体 5 倍最近邻放大
    ground = Image.new("RGB", (32 * 5 + 256 + 40, 160), (110, 105, 79))
    gd = ImageDraw.Draw(ground)
    gd.rectangle([0, 0, 31 * 5 + 8, 159], fill=(110, 105, 79))
    x = 4
    for name in ("sign_a.png", "sign_b.png", "sign_c.png", "sign_d.png"):
        s = Image.open(os.path.join(OUT, name)).convert("RGBA")
        ground.paste(s, (x, 80), s)
        x += 36
    # 坝瓦平铺 8×2
    tile = Image.open(os.path.join(OUT, "dam_wall.png")).convert("RGB")
    for ty in range(2):
        for tx in range(8):
            ground.paste(tile, (196 + tx * 32, 16 + ty * 64))
    prev = ground.resize((ground.width * 4, ground.height * 4), Image.NEAREST)
    prev.save(PREVIEW)
    print("PREVIEW", PREVIEW, prev.size)


if __name__ == "__main__":
    main()