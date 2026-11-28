# -*- coding: utf-8 -*-
from PIL import Image
S=32
def to32(p):
    im=Image.open(p).convert("RGB"); w,h=im.size
    # 只裁 1/8 见方的局部（128x128），保住大尺度结构，不被 16px 块平均掉
    c=w//8; x0=(w-c)//2; y0=(h-c)//2
    im=im.crop((x0,y0,x0+c,y0+c)).resize((S,S),Image.NEAREST)
    return im.quantize(colors=16,method=Image.MEDIANCUT).convert("RGB")
a=to32("lab/_shots/ai_cliff_a.png"); b=to32("lab/_shots/ai_cliff_b.png")
a.save("lab/_shots/ai_cliff_a_32b.png"); b.save("lab/_shots/ai_cliff_b_32b.png")
pro=Image.open("assets/village/scene/cliff_rock.png").convert("RGB").quantize(colors=16,method=Image.MEDIANCUT).convert("RGB")
names=[("procedural",pro),("AI-A crop128",a),("AI-B crop128",b)]
W=S*3*4; canvas=Image.new("RGB",(W*3+40,W),(20,20,20))
for i,(n,t) in enumerate(names):
    tile=Image.new("RGB",(S*3,S*3))
    for ty in range(3):
        for tx in range(3): tile.paste(t,(tx*S,ty*S))
    canvas.paste(tile.resize((W,W),Image.NEAREST),(i*(W+20),0))
canvas.save("lab/_shots/cliff_cmp2.png")
print("ok")
