# -*- coding: utf-8 -*-
from PIL import Image
S=32
def to32(p, box=None):
    im=Image.open(p).convert("RGB")
    if box: im=im.crop(box)
    else:
        w,h=im.size; m=min(w,h)//4; im=im.crop((m,m,w-m,h-m))
    im=im.resize((S,S),Image.NEAREST)
    return im.quantize(colors=16,method=Image.MEDIANCUT).convert("RGB")
pro=Image.open("assets/village/scene/cliff_rock.png").convert("RGB").quantize(colors=16,method=Image.MEDIANCUT).convert("RGB")
a=to32("lab/_shots/ai_cliff_a.png"); a.save("lab/_shots/ai_cliff_a_32.png")
b=to32("lab/_shots/ai_cliff_b.png"); b.save("lab/_shots/ai_cliff_b_32.png")
# 3x3 平铺对比（4 倍）：procedural / AI-A / AI-B
names=[("procedural",pro),("AI-A",a),("AI-B",b)]
W=S*3*4; canvas=Image.new("RGB",(W*3+40, W),(20,20,20))
for i,(n,t) in enumerate(names):
    tile=Image.new("RGB",(S*3,S*3))
    for ty in range(3):
        for tx in range(3): tile.paste(t,(tx*S,ty*S))
    tile=tile.resize((S*3*4,S*3*4),Image.NEAREST)
    canvas.paste(tile,(i*(W+20),0))
canvas.save("lab/_shots/cliff_cmp.png")
print("saved cmp; colors a=",len(set(a.getdata())),"b=",len(set(b.getdata())))
