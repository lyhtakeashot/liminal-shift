import sys, os, shutil
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
from collections import deque

src = r"assets/npc_raw/_ref/1cac460792d44dadaecbb2d366d40a18.png"
dst = r"assets/npc_raw\v5_w1.png"
shutil.copy(src, dst)
im = Image.open(dst).convert("RGBA")
print("size", im.size)

def cut_bg(img, thr=236):
    w, h = img.size
    px = img.load()
    seen = [[False]*w for _ in range(h)]
    q = deque()
    for x in range(w):
        for y in (0, h-1):
            q.append((x, y))
    for y in range(h):
        for x in (0, w-1):
            q.append((x, y))
    while q:
        x, y = q.popleft()
        if x < 0 or y < 0 or x >= w or y >= h or seen[y][x]:
            continue
        seen[y][x] = True
        r, g, b, a = px[x, y]
        if a == 0 or (r >= thr and g >= thr and b >= thr):
            px[x, y] = (r, g, b, 0)
            q.extend(((x+1, y), (x-1, y), (x, y+1), (x, y-1)))
    return img

im = cut_bg(im)
bb = im.getbbox()
print("bbox", bb)
f = im.crop(bb)
w, h = f.size
print("figure", f.size, "aspect", round(w/h, 3))

S = 32
# 高度占满 30px，宽度按比例，超宽就按宽缩
scale = min(30.0 / h, 28.0 / w)
nw, nh = max(1, round(w*scale)), max(1, round(h*scale))
small = f.resize((nw, nh), Image.LANCZOS)
# LANCZOS 后会出半透明毛边，按 alpha 阈值二值化，保住像素风
sp = small.load()
for y in range(nh):
    for x in range(nw):
        r, g, b, a = sp[x, y]
        sp[x, y] = (r, g, b, 255) if a >= 128 else (0, 0, 0, 0)

out = Image.new("RGBA", (S, S), (0, 0, 0, 0))
ox, oy = (S-nw)//2, S - nh
out.alpha_composite(small, (ox, oy))
p32 = r"assets/npc_raw\_ref\v5_w1_32.png"
out.save(p32)
print("saved", p32, out.size, "opaque", sum(1 for q in out.getdata() if q[3] != 0))

# 预览：主角 | 这次 W1 | 上一轮 I2I | 上一轮 T2I，各 8 倍
hero = Image.open(r"美术资产/主角/Sprite-主角-Sheet.png").convert("RGBA").crop((0,0,32,32))
a = Image.open(r"assets/npc_raw\_ref\56a56d_32.png").convert("RGBA")
b = Image.open(r"assets/npc_raw\_ref\967125_32.png").convert("RGBA")
order = [("hero", hero), ("v5", out), ("i2i", a), ("t2i", b)]
Z = 10
prev = Image.new("RGBA", (32*Z*len(order), 32*Z), (228, 224, 216, 255))
for i, (n, g) in enumerate(order):
    prev.alpha_composite(g.resize((32*Z, 32*Z), Image.NEAREST), (i*32*Z, 0))
pv = r"assets/npc_raw\_ref\cmp_v5_32.png"
prev.save(pv)
print("preview", pv, prev.size)
