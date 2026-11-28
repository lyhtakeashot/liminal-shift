import sys, colorsys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image

src = Image.open(r"assets/npc_raw/_ref/v5_w1_32.png").convert("RGBA")
W, H = src.size
px = src.load()

# 1) 提对比 + 提饱和（把 32px 下糊成一团的暗部拉开）
out = Image.new("RGBA", (W, H), (0,0,0,0))
op = out.load()
for y in range(H):
    for x in range(W):
        r, g, b, a = px[x, y]
        if a == 0:
            continue
        h, l, s = colorsys.rgb_to_hls(r/255, g/255, b/255)
        l = max(0.0, min(1.0, (l - 0.5) * 1.18 + 0.5 + 0.03))
        s = min(1.0, s * 1.30)
        r, g, b = colorsys.hls_to_rgb(h, l, s)
        op[x, y] = (int(r*255), int(g*255), int(b*255), 255)

# 2) 加 1px 深色描边（主角有粗描边，这是风格统一的唯一硬指标）
OL = (18, 16, 14, 255)
edge = []
for y in range(H):
    for x in range(W):
        if op[x, y][3] != 0:
            continue
        for dx, dy in ((1,0),(-1,0),(0,1),(0,-1)):
            nx, ny = x+dx, y+dy
            if 0 <= nx < W and 0 <= ny < H and op[nx, ny][3] != 0:
                edge.append((x, y)); break
for x, y in edge:
    op[x, y] = OL

p = r"assets/npc_raw/_ref\v5_w1_32_ink.png"
out.save(p)
opaque = sum(1 for y in range(H) for x in range(W) if op[x, y][3] != 0)
print("inked", p, "opaque", opaque, "edge_px", len(edge))

# 预览：主角 | 原始 32 | 描边版 32，各 12 倍
hero = Image.open(r"美术资产/主角/Sprite-主角-Sheet.png").convert("RGBA").crop((0,0,32,32))
items = [hero, src, out]
Z = 12
prev = Image.new("RGBA", (32*Z*len(items), 32*Z), (228, 224, 216, 255))
for i, g in enumerate(items):
    prev.alpha_composite(g.resize((32*Z, 32*Z), Image.NEAREST), (i*32*Z, 0))
pv = r"assets/npc_raw\_ref\cmp_v5_ink.png"
prev.save(pv)
print("preview", pv, prev.size)

# 游戏实际大小预览：不放大，整张 32px 贴在一起
row = Image.new("RGBA", (32*len(items), 32), (228, 224, 216, 255))
for i, g in enumerate(items):
    row.alpha_composite(g, (i*32, 0))
row.save(r"assets/npc_raw\_ref\cmp_v5_actual.png")
print("actual-size -> cmp_v5_actual.png")
