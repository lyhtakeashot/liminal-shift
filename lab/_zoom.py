import sys; sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
im=Image.open(r"lab\_shots\npc_a2_well_close.png").convert("RGB")
box=(560,270,760,470)
c=im.crop(box)
c.resize((c.width*4,c.height*4),Image.NEAREST).save(r"lab\_shots\_zoom_well.png")
print("zoom saved", c.size)
