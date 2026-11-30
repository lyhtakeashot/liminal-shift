import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
p="assets/village/props/qiangji_ankan_1x4.png"
im=Image.open(p).convert("RGBA")
print("size",im.size)
cols={}
for y in range(im.size[1]):
    for x in range(im.size[0]):
        c=im.getpixel((x,y))
        cols[c]=cols.get(c,0)+1
top=sorted(cols.items(),key=lambda kv:-kv[1])[:8]
for c,n in top: print(c,n)
im.resize((im.size[0]*6,im.size[1]*6),Image.NEAREST).save("lab/_shots/_zz_orig_niche.png")
