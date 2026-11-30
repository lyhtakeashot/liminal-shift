import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
for n in ["road_tiles_l8","road_a5_tiles_l8","field_tiles_l8","river_tiles_l8"]:
    im=Image.open(f"assets/village/scene/{n}.png").convert("RGBA"); px=im.load()
    from collections import Counter
    c=Counter(px[x,y] for x in range(32) for y in range(32))
    print(f"--- {n} 色数={len(c)}")
    for col,cnt in c.most_common(8):
        xs=[x for x in range(32) for y in range(32) if px[x,y]==col]
        ys=[y for x in range(32) for y in range(32) if px[x,y]==col]
        print(f"   {col} x{cnt}  x:{min(xs)}..{max(xs)} y:{min(ys)}..{max(ys)}")
