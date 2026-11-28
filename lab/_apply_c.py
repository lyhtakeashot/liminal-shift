import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
exec(open(r"lab\_dnc.py",encoding="utf-8-sig").read().split("sheet([hero,c1,c2]")[0])
def widen(im,fx):
    r=im.resize((max(1,int(round(im.width*fx))),im.height),Image.NEAREST)
    c=Image.new("RGBA",(32,32),(0,0,0,0))
    c.alpha_composite(r,((32-r.width)//2,31-r.height))
    return c
v=outline(poster(widen(a,1.35)))
# 备份现役派生版，写入候选
import shutil, os
if os.path.exists(r"assets\npc\w1.png"): shutil.copy(r"assets\npc\w1.png", r"lab\_shots\_w1_derived_backup.png")
v.save(r"assets\npc\w1.png")
print("w1 <- AI C x1.35")
