import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
exec(open(r"lab\_dnc.py",encoding="utf-8-sig").read().split("sheet([hero,c1,c2]")[0])

src=cut(Image.open(r"assets\npc_raw\w1_edit1.png"))
bb=src.getbbox(); body=src.crop(bb); W,H=body.size
sc=31.0/H
a=body.resize((max(1,int(round(W*sc))),31),Image.NEAREST)
c=Image.new("RGBA",(32,32),(0,0,0,0)); c.alpha_composite(a,((32-a.width)//2,32-a.height))

# 对比度拉一档，再限到 10 色 —— 32px 下只有高对比的大色块读得出来
def boost(im,f=1.18):
    o=Image.new("RGBA",(32,32),(0,0,0,0))
    for y in range(32):
        for x in range(32):
            p=im.getpixel((x,y))
            if p[3]==0: continue
            o.putpixel((x,y),tuple(min(255,max(0,int((v-128)*f+128))) for v in p[:3])+(255,))
    return o

b=boost(c)
for n in (10,12):
    p=outline(poster(b,n))
    sheet([hero,p],"_edit1_b%d"%n)
