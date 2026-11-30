import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
names=["ground_a1_tiles","ground_a2_tiles","ground_a3_tiles","ground_a4_tiles_l8","ground_a5_tiles_l8",
       "field_tiles_l8","road_tiles_l8","road_a5_tiles_l8","river_tiles_l8","floor_a5"]
Z=8; W=32*Z
sheet=Image.new("RGB",(W*5+40, W*2+40),(30,30,30))
for i,n in enumerate(names):
    im=Image.open(f"assets/village/scene/{n}.png").convert("RGB")
    # 平铺 2x2 看接缝，再放大
    t=Image.new("RGB",(64,64)); t.paste(im,(0,0)); t.paste(im,(32,0)); t.paste(im,(0,32)); t.paste(im,(32,32))
    t=t.resize((W,W),Image.NEAREST)
    x=(i%5)*(W+8); y=(i//5)*(W+8)
    sheet.paste(t,(x,y))
sheet.save("lab/_shots/_tiles_zoom.png")
print("OK", sheet.size)
