import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
for f in ("assets/npc/w1_a1_1926.png","assets/npc/w2_a1_1926.png","assets/npc/w3_a5_2026.png"):
    im=Image.open(f).convert("RGBA"); px=im.load()
    pts=[(x,y,px[x,y][:3]) for y in range(0,26) for x in range(im.width) if px[x,y][3]>0 and px[x,y][:3] in {(166,156,132),(184,184,177),(188,177,156)}]
    print(f, len(pts), pts[:12])
