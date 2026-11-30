import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
im=Image.open("assets/village/scene/field_a2.png").convert("RGBA")
print("field_a2", im.size)
crop=im.crop((0,0,128,128)).resize((512,512),Image.NEAREST)
crop.save("lab/_shots/_field_a2_zoom.png")
# 统计 32x32 单元内是否周期性重复
px=im.load()
cell=[tuple(px[x,y]) for x in range(32) for y in range(32)]
same=all(tuple(px[x+32,y])==tuple(px[x,y]) for x in range(32) for y in range(32))
print("前 32px 两格完全相同（水平周期 32）:", same)
print("OK")
