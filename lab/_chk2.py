import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
im=Image.open(r"lab\_shots\npc_a2_well_close.png").convert("RGB")
print("px(640,310)",im.getpixel((640,310)))
print("px(630,300)",im.getpixel((630,300)))
im.crop((580,270,720,400)).resize((560,520),Image.NEAREST).save(r"lab\_shots\_zoom_well.png")
print("zoom rewritten")
