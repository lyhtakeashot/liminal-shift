import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image, ImageDraw
rows=[]
for n in "ABC":
    im=Image.open(f"lab/_shots/cand_{n}.png").convert("RGB").crop((0,520,1280,720))
    rows.append((n,im))
W=1280; H=sum(r[1].height+22 for r in rows)
sheet=Image.new("RGB",(W,H),(16,16,16)); d=ImageDraw.Draw(sheet); y=0
for n,im in rows:
    d.text((8,y+4),f"variant {n}",(255,225,120)); sheet.paste(im,(0,y+20)); y+=im.height+22
sheet.save("lab/_shots/_crag_3way.png"); print(sheet.size)
