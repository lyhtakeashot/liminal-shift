import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image

inked = Image.open(r"assets/npc_raw/_ref/v5_w1_32_ink.png").convert("RGBA")
bb = inked.getbbox()
f = inked.crop(bb)
w, h = f.size
print("inked figure", w, h)

# chibi 化：横向拉宽 1.55×、纵向压 0.82×，再放进 32×32、脚贴底
nw, nh = max(1, round(w*1.55)), max(1, round(h*0.82))
small = f.resize((nw, nh), Image.LANCZOS)
sp = small.load()
for y in range(nh):
    for x in range(nw):
        r, g, b, a = sp[x, y]
        sp[x, y] = (r, g, b, 255) if a >= 128 else (0, 0, 0, 0)
if nw > 30:
    nw = 30
    small = small.crop((0, 0, nw, nh))
out = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
out.alpha_composite(small, ((32-nw)//2, 32-nh))
p = r"assets/npc_raw\_ref\v5_w1_chibi_ink.png"
out.save(p)
print("chibi", w, h, "->", nw, nh, "->", p)

hero = Image.open(r"美术资产/主角/Sprite-主角-Sheet.png").convert("RGBA").crop((0,0,32,32))
raw = Image.open(r"assets/npc_raw/_ref/v5_w1_32.png").convert("RGBA")
items = [hero, raw, inked, out]
Z = 12
prev = Image.new("RGBA", (32*Z*len(items), 32*Z), (228, 224, 216, 255))
for i, g in enumerate(items):
    prev.alpha_composite(g.resize((32*Z, 32*Z), Image.NEAREST), (i*32*Z, 0))
prev.save(r"assets/npc_raw\_ref\cmp_v5_final.png")
print("preview -> cmp_v5_final.png", prev.size)

row = Image.new("RGBA", (32*len(items), 32), (228, 224, 216, 255))
for i, g in enumerate(items):
    row.alpha_composite(g, (i*32, 0))
row.resize((32*len(items)*6, 32*6), Image.NEAREST).save(r"assets/npc_raw\_ref\cmp_v5_final_6x.png")
print("6x -> cmp_v5_final_6x.png")
