import json,sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image, ImageDraw
S=32; Z=24
d=json.load(open("data/frames.json",encoding="utf-8"))
fr=[f for f in d["frames"] if f["id"]=="a5_2026"][0]
x0,x1,y0,y1=128,140,44,60
W,H=(x1-x0)*Z,(y1-y0)*Z
im=Image.new("RGB",(W,H),(255,255,255)); dr=ImageDraw.Draw(im)
def poly(pts,fill):
    dr.polygon([((p[0]/S-x0)*Z,(p[1]/S-y0)*Z) for p in pts],fill=fill)
for s in fr["shapes"]:
    if s.get("label")=="崖" and "points" in s: poly(s["points"],(150,150,150))
for s in fr["shapes"]:
    if s.get("road"):
        if "points" in s: poly(s["points"],(205,195,175))
        elif "rect" in s:
            x,y,w,h=s["rect"]; dr.rectangle([(x/S-x0)*Z,(y/S-y0)*Z,((x+w)/S-x0)*Z,((y+h)/S-y0)*Z],fill=(205,195,175))
for s in fr["shapes"]:
    if s.get("label")=="隧道" and "points" in s: poly(s["points"],(0,0,0))
for gy in range(y0,y1+1): dr.line([(0,(gy-y0)*Z),(W,(gy-y0)*Z)],fill=(120,120,120))
for gx in range(x0,x1+1): dr.line([((gx-x0)*Z,0),((gx-x0)*Z,H)],fill=(120,120,120))
for gy in range(y0,y1): dr.text((2,(gy-y0)*Z+6),str(gy),fill=(200,0,0))
for gx in range(x0,x1): dr.text(((gx-x0)*Z+4,H-14),str(gx),fill=(0,60,200))
im=im.resize((W*2,H*2),Image.NEAREST); im.save("lab/_shots/mouth_zoom.png")
print("ok")
