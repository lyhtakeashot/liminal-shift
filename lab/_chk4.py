import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
im=Image.open(r"lab\_shots\cmp_sprite.png").convert("RGB")
print("npc _draw px(640,310)", im.getpixel((640,310)))
print("sprite node px(740,306)", im.getpixel((740,306)))
print("sprite node px(750,315)", im.getpixel((750,315)))
im.crop((600,280,800,360)).resize((800,320),Image.NEAREST).save(r"lab\_shots\_zoom_cmp.png")
