import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image, ImageDraw
rows=[("A  龟裂面（多边形贴合）","cand_A"),("B  大块直缝","cand_B"),("C  密碎块","cand_C"),("D  卵石堆（无黑洞）","cand_P")]
ims=[]
for lbl,n in rows:
    im=Image.open(f"lab/_shots/{n}.png").convert("RGB").crop((0,540,1280,720))
    im=im.resize((im.width//2,im.height//2),Image.LANCZOS)
    ims.append((lbl,im))
W=640; H=sum(i.height+18 for _,i in ims)
sheet=Image.new("RGB",(W,H),(16,16,16)); d=ImageDraw.Draw(sheet); y=0
for lbl,im in ims:
    d.text((6,y+3),lbl,(255,225,120)); sheet.paste(im,(0,y+16)); y+=im.height+18
sheet.save("lab/_shots/_crag_4way.png"); print(sheet.size)
