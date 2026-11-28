import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
im = Image.open("lab/_shots/cliff_south.png").convert("RGB")
box = (420, 400, 900, 620)   # 田与崖的交界
c = im.crop(box).resize(((box[2]-box[0])*3, (box[3]-box[1])*3), Image.NEAREST)
c.save("lab/_shots/_cliff_zoom.png")
print("zoom", c.size)
