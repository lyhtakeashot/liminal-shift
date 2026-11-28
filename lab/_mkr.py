import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
im=Image.new("RGBA",(32,32),(0,0,0,0))
for y in range(32):
    for x in range(32):
        if x==0 or y==0 or x==31 or y==31: im.putpixel((x,y),(0,0,0,255))
        else: im.putpixel((x,y),(255,0,0,255))
im.save(r"assets/npc/w1.png")
print("red square written", im.size)
