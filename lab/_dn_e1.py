import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
exec(open(r"lab\_dnc.py",encoding="utf-8-sig").read().split("sheet([hero,c1,c2]")[0])

src=cut(Image.open(r"assets\npc_raw\w1_edit1.png"))
bb=src.getbbox(); body=src.crop(bb); W,H=body.size
print("bbox",bb,"size",body.size)
sc=30.0/H
a=body.resize((max(1,int(round(W*sc))),30),Image.NEAREST)
c=Image.new("RGBA",(32,32),(0,0,0,0)); c.alpha_composite(a,((32-a.width)//2,31-a.height))
for n in (14,20):
    p=outline(poster(c,n))
    sheet([hero,p],"_edit1_%d"%n)
c.save(r"lab\_shots\_edit1_raw32.png")
