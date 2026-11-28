import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
from collections import Counter
crops=[("b00.jpg",(40,150,240,260)),("b08.jpg",(60,60,260,180)),("b18.jpg",(60,60,300,180)),("b11.jpg",(60,100,260,220))]
out=[]
for name,box in crops:
    im=Image.open("lab/_sdvref/"+name).convert("RGB")
    print(name,im.size,"box",box)
    c=im.crop(box)
    c=c.resize((c.width*5,c.height*5),Image.NEAREST)
    out.append(c)
W=max(c.width for c in out); H=sum(c.height+22 for c in out)
sheet=Image.new("RGB",(W,H),(20,20,20))
from PIL import ImageDraw
d=ImageDraw.Draw(sheet); y=0
for (name,box),c in zip(crops,out):
    d.text((4,y+4),f"{name} {box}",(255,230,120)); sheet.paste(c,(0,y+20)); y+=c.height+22
sheet.save("lab/_shots/_sdv_cliff_zoom.png")
print("saved",sheet.size)
