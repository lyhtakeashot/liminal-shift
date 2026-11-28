import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
im=Image.open(r"lab\_shots\cmp_sprite.png").convert("RGB")
print("hero/npc rect px(640,310)", im.getpixel((640,310)))
print("sprite rect  px(736,290)", im.getpixel((736,290)))
im.crop((560,240,800,400)).resize((960,640),Image.NEAREST).save(r"lab\_shots\_zoom_cmp.png")
print("zoom saved")
