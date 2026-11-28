import sys, random
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image

# 32x32 院墙瓦：夯土 + 碎砖，上沿受光、下沿积土。可平铺（横向砖错缝按 32 模）。
T = 32
rnd = random.Random(4242)
BASE = (150, 132, 104)
DARK = (118, 102, 78)
LITE = (172, 155, 125)
MORTAR = (104, 92, 72)
SOIL = (128, 110, 82)

img = Image.new("RGB", (T, T), BASE)
px = img.load()
# 砖块：两行，每行 4 块 8 宽（错缝位移 4）
for row in range(2):
    y0 = row * 16
    shift = 4 if row % 2 else 0
    for i in range(5):
        x0 = (i * 8 + shift) % T
        for dy in range(1, 15):
            y = y0 + dy
            if y >= T:
                continue
            for dx in range(1, 8):
                x = (x0 + dx) % T
                # 每块砖略有明度差
                k = rnd.uniform(0.94, 1.06)
                r, g, b = BASE
                px[x, y] = (min(255, int(r * k)), min(255, int(g * k)), min(255, int(b * k)))
    # 横缝
    for x in range(T):
        px[x, y0] = MORTAR

# 噪点 + 顶部受光 + 底部积土
for y in range(T):
    for x in range(T):
        r, g, b = px[x, y]
        n = rnd.randint(-6, 6)
        r, g, b = r + n, g + n, b + n
        if y <= 1:
            r, g, b = LITE
        elif y >= 30:
            r, g, b = SOIL
        elif y == 29:
            r, g, b = (int(r * 0.92), int(g * 0.92), int(b * 0.92))
        px[x, y] = (max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b)))

img.save("assets/village/scene/wall_courtyard.png")
img.resize((256, 256), Image.NEAREST).save("lab/_shots/wall_courtyard_x8.png")
print("OK wall 32x32")
