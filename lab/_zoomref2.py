import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image, ImageDraw
crops=[("b00.jpg",(0,280,160,500)),("b00.jpg",(120,300,280,470)),("b08.jpg",(150,80,320,200)),("b08.jpg",(0,300,200,464)),("b18.jpg",(300,60,520,200))]
tiles=[]
for name,box in crops:
    im=Image.open("lab/_sdvref/"+name).convert("RGB")
    box=(max(0,box[0]),max(0,box[1]),min(im.width,box[2]),min(im.height,box[3]))
    c=im.crop(box); c=c.resize((c.width*6,c.height*6),Image.NEAREST)
    tiles.append((f"{name}{box}",c))
W=max(t[1].width for t in tiles); H=sum(t[1].height+20 for t in tiles)
sheet=Image.new("RGB",(W,H),(15,15,15)); d=ImageDraw.Draw(sheet); y=0
for lbl,c in tiles:
    d.text((4,y+3),lbl,(255,230,120)); sheet.paste(c,(0,y+18)); y+=c.height+20
sheet.save("lab/_shots/_sdv_cliff_zoom2.png"); print(sheet.size)
