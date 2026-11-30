import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
a=Image.open("lab/_shots/axis_time.png").convert("RGB")
b=Image.open("lab/_shots/axis_space.png").convert("RGB")
# 玩家周边 96x96 各裁一张，拼一起看遮挡关系
for n,im,box in (("time",a,(592,312,688,408)),("space",b,(558,392,654,488))):
    c=im.crop(box).resize((384,384),Image.NEAREST)
    c.save(f"lab/_shots/_zz_pl_{n}.png")
print("ok")
