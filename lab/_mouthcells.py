import json,sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image, ImageDraw, ImageFont
S=32.0
d=json.load(open("data/frames.json",encoding="utf-8"))
fr=[f for f in d["frames"] if f["id"]=="a5_2026"][0]
def inpoly(x,y,pts):
    c=False; n=len(pts)
    for i in range(n):
        x1,y1=pts[i]; x2,y2=pts[(i+1)%n]
        if ((y1>y)!=(y2>y)) and (x < (x2-x1)*(y-y1)/(y2-y1)+x1): c=not c
    return c
GX0,GX1,GY0,GY1=128,144,44,60
CW=28
img=Image.new("RGB",((GX1-GX0)*CW+60,(GY1-GY0)*CW+40),(24,24,24))
dr=ImageDraw.Draw(img)
for gy in range(GY0,GY1):
    dr.text((2,10+(gy-GY0)*CW+CW//2-6),str(gy),fill=(160,160,160))
for gx in range(GX0,GX1):
    dr.text((60+(gx-GX0)*CW+4,6),str(gx),fill=(160,160,160))
for gy in range(GY0,GY1):
    for gx in range(GX0,GX1):
        px,py=gx+0.5,gy+0.5
        kind="."
        for s in fr["shapes"]:
            if not s.get("solid"): continue
            if s.get("type")=="rect":
                x,y,w,h=s["rect"]; 
                if x/S<=px<(x+w)/S and y/S<=py<(y+h)/S: kind="W"
            elif s.get("type")=="polygon":
                pts=[(p[0]/S,p[1]/S) for p in s["points"]]
                if inpoly(px,py,pts):
                    lab=s.get("label","")
                    kind = "T" if lab=="隧道" else ("C" if lab=="崖" else "W")
        cx=60+(gx-GX0)*CW; cy=10+(gy-GY0)*CW
        col={"C":(120,120,120),"T":(0,0,0),"W":(70,50,40)}.get(kind,(46,84,46))
        dr.rectangle([cx+1,cy+1,cx+CW-2,cy+CW-2],fill=col,outline=(15,15,15))
        if kind in("C",): dr.text((cx+8,cy+8),"C",fill=(255,255,255))
        if kind=="T": dr.text((cx+8,cy+8),"T",fill=(255,60,60))
img=img.resize((img.width*2,img.height*2),Image.NEAREST)
img.save("lab/_shots/_mouth_east_cells.png")
print("saved lab/_shots/_mouth_east_cells.png  C=崖 T=隧道 W=其他实心 .=空")
