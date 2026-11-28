import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
exec(open(r"lab\_dnc.py",encoding="utf-8-sig").read().split("sheet([hero,c1,c2]")[0])

# 主角 29 色调色板
pal=[]
for y in range(32):
    for x in range(32):
        p=hero.getpixel((x,y))
        if p[3]>0 and p[:3] not in pal: pal.append(p[:3])
print("hero palette",len(pal))

def to_palette(im):
    out=Image.new("RGBA",(32,32),(0,0,0,0))
    for y in range(32):
        for x in range(32):
            p=im.getpixel((x,y))
            if p[3]==0: continue
            best=min(pal,key=lambda c:(c[0]-p[0])**2+(c[1]-p[1])**2+(c[2]-p[2])**2)
            out.putpixel((x,y),best+(255,))
    return out

def widen(im,fx):
    r=im.resize((max(1,int(round(im.width*fx))),im.height),Image.NEAREST)
    c=Image.new("RGBA",(32,32),(0,0,0,0))
    c.alpha_composite(r,((32-r.width)//2,31-r.height))
    return c

base=widen(a,1.35)
v_pal=to_palette(base)
v_pal2=outline(v_pal)
sheet([hero,base,v_pal2],"_cmpC3")
