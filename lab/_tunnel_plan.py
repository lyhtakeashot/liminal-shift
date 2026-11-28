import json,sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image, ImageDraw
S=32; Z=16
d=json.load(open("data/frames.json",encoding="utf-8"))
fr=[f for f in d["frames"] if f["id"]=="a5_2026"][0]
x0,x1,y0,y1=118,150,42,64
W,H=(x1-x0)*Z,(y1-y0)*Z
im=Image.new("RGB",(W,H),(235,235,235)); dr=ImageDraw.Draw(im)
def poly(pts,fill):
    dr.polygon([((p[0]/S-x0)*Z,(p[1]/S-y0)*Z) for p in pts],fill=fill)
def rect(r,fill):
    x,y,w,h=r; dr.rectangle([(x/S-x0)*Z,(y/S-y0)*Z,((x+w)/S-x0)*Z,((y+h)/S-y0)*Z],fill=fill)
for s in fr["shapes"]:
    if s.get("label")=="崖" and "points" in s: poly(s["points"],(139,139,139))
for s in fr["shapes"]:
    if s.get("road"):
        if "points" in s: poly(s["points"],(185,176,154))
        elif "rect" in s: rect(s["rect"],(185,176,154))
for s in fr["shapes"]:
    if s.get("label")=="隧道" and "points" in s: poly(s["points"],(0,0,0))
for gy in range(y0,y1+1): dr.line([(0,(gy-y0)*Z),(W,(gy-y0)*Z)],fill=(210,210,210))
for gx in range(x0,x1+1): dr.line([((gx-x0)*Z,0),((gx-x0)*Z,H)],fill=(210,210,210))
for gy in range(46,58): dr.text((2,(gy-y0)*Z+2),str(gy),fill=(200,0,0))
for gx in range(120,x1,5): dr.text(((gx-x0)*Z+2,H-12),str(gx),fill=(0,80,200))
im=im.resize((W*2,H*2),Image.NEAREST); im.save("lab/_shots/tunnel_plan_a5.png")
print("saved",im.size)
