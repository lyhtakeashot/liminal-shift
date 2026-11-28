import sys,os,shutil
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image, ImageDraw
im=Image.open("lab/_sdvref/b00.jpg").convert("RGB")
cands=[(40,380),(64,400),(96,360),(120,420)]
tiles=[]
for (x,y) in cands:
    p=im.crop((x,y,x+16,y+16)).resize((32,32),Image.NEAREST)
    tiles.append((f"({x},{y})",p))
# tiled preview 6x3
W=6*32; H=3*32
sheet=Image.new("RGB",(len(tiles)*(W+8),H+22),(15,15,15))
d=ImageDraw.Draw(sheet)
x0=0
for lbl,p in tiles:
    d.text((x0+2,3),lbl,(255,230,120))
    for gy in range(3):
        for gx in range(6):
            sheet.paste(p,(x0+gx*32,20+gy*32))
    x0+=W+8
sheet=sheet.resize((sheet.width*3,sheet.height*3),Image.NEAREST)
sheet.save("lab/_shots/_sdv_tile_cands.png")
print(sheet.size)
