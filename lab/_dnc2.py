import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
src_txt=open(r"lab\_dnc.py",encoding="utf-8-sig").read().split("sheet([hero,c1,c2]")[0]
exec(src_txt)

def widen(im,fx):
    w=max(1,int(round(im.width*fx)))
    r=im.resize((w,im.height),Image.NEAREST)
    c=Image.new("RGBA",(32,32),(0,0,0,0))
    c.alpha_composite(r,((32-r.width)//2,31-r.height))
    return outline(poster(c))

a135=widen(a,1.35); a155=widen(a,1.55)
sheet([hero,a,a135,a155],"_cmpC2")
