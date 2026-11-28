import json
from PIL import Image
im=Image.open("lab/_shots/dress_shot_south.png").convert("RGB")
off=(960,2740)
# 找画面右上那块深褐色区域的像素包围盒（颜色接近 (60,48,36)）
xs=[];ys=[]
for y in range(30,300):
    for x in range(950,1280):
        r,g,b=im.getpixel((x,y))
        if 40<r<110 and g<80 and b<75 and r>g+8:
            xs.append(x);ys.append(y)
if xs:
    print("px bbox",min(xs),min(ys),max(xs),max(ys))
    print("world bbox",min(xs)+off[0],min(ys)+off[1],max(xs)+off[0],max(ys)+off[1])
    print("cell bbox",(min(xs)+off[0])//32,(min(ys)+off[1])//32,(max(xs)+off[0])//32,(max(ys)+off[1])//32)
d=json.load(open("data/frames.json",encoding="utf-8"))
X0,Y0,X1,Y1=1950,2700,2300,3000
for f in d["frames"]:
    for s in f["shapes"]:
        t=s["type"]
        if t=="house":
            x,y=s["pos"]
            if x<X1 and y<Y1: print(f["id"],"house",s["id"],s["pos"])
        elif t=="polygon":
            ps=[p for p in s["points"] if X0<=p[0]<=X1 and Y0<=p[1]<=Y1]
            if ps: print(f["id"],"poly",repr(s.get("label")),"pts_in_box",len(ps),"of",len(s["points"]))
        elif t=="rect":
            x,y,w,h=s["rect"]
            if x<X1 and x+w>X0 and y<Y1 and y+h>Y0: print(f["id"],"rect",repr(s.get("label")),s["rect"])
        elif t=="circle":
            cx,cy=s["center"]
            if X0-200<cx<X1+200 and Y0-200<cy<Y1+200: print(f["id"],"circle",repr(s.get("label")),s["center"],s["radius"])
