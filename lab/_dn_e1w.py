import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
exec(open(r"lab\_dnc.py",encoding="utf-8-sig").read().split("sheet([hero,c1,c2]")[0])

src=cut(Image.open(r"assets\npc_raw\w1_edit1.png"))
bb=src.getbbox(); body=src.crop(bb); W,H=body.size
sc=31.0/H
a=body.resize((max(1,int(round(W*sc))),31),Image.NEAREST)
def widen(im,fx):
    r=im.resize((max(1,int(round(im.width*fx))),im.height),Image.NEAREST)
    c=Image.new("RGBA",(32,32),(0,0,0,0))
    c.alpha_composite(r,((32-r.width)//2,32-r.height))
    return c
def boost(im,f=1.15):
    o=Image.new("RGBA",(32,32),(0,0,0,0))
    for y in range(32):
        for x in range(32):
            p=im.getpixel((x,y))
            if p[3]==0: continue
            o.putpixel((x,y),tuple(min(255,max(0,int((v-128)*f+128))) for v in p[:3])+(255,))
    return o
outs=[hero]
for fx in (1.35,1.5,1.65):
    outs.append(outline(poster(boost(widen(a,fx)),16)))
sheet(outs,"_edit1_w")
