import sys,json
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image, ImageChops
now=Image.open("lab/_shots/plan_a5_2026.png").convert("RGB")
old=Image.open(r"C:\Users\lyh\.dsh\attachments\v1\objects\48\48afc22a6f83f44008cb89258a70faed93578450050e4be0eabea15014523228").convert("RGB")
d=ImageChops.difference(now,old).convert("L")
mask=d.point(lambda v: 255 if v>8 else 0)
out=old.copy()
px=out.load(); mk=mask.load()
w,h=out.size
for y in range(h):
    for x in range(w):
        if mk[x,y]: px[x,y]=(255,0,0)
out.save("lab/_shots/plan_diff_vs_old.png")
print("diff saved", w, h)
