import sys, os, glob
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image

def prep(p, size=32):
    im=Image.open(p).convert("RGB")
    # 白底裁出人物
    px=im.load(); W,H=im.size
    import numpy as np
    a=np.asarray(im).astype(int)
    mask=(a.sum(axis=2) < 720)   # 非近白
    ys,xs=np.where(mask)
    box=(xs.min(),ys.min(),xs.max()+1,ys.max()+1)
    im=im.crop(box)
    w,h=im.size; side=max(w,h); pad=int(side*0.08)
    c=Image.new("RGB",(side+2*pad,side+2*pad),(255,255,255))
    c.paste(im,(pad+(side-w)//2,pad+(side-h)//2))
    small=c.resize((size,size),Image.BOX)
    q=small.quantize(colors=16,method=Image.MEDIANCUT).convert("RGB")
    return c, small, q

hero=Image.open("美术资产/主角/Sprite-主角-Sheet.png").convert("RGBA")
f=hero.crop((9*32,0,10*32,32))
bb=f.getbbox(); f=f.crop(bb)
side=max(f.size); c=Image.new("RGB",(side+int(side*.08)*2,side+int(side*.08)*2),(255,255,255))
pad=int(side*.08); c.paste(f,(pad,pad),f if f.mode=="RGBA" else None)
hero32=c.resize((32,32),Image.BOX).convert("RGB")

tiles=[("hero",hero32)]
for p in ["assets/npc_raw/_ref/56a56dda5c3f4cef954c84240904572f.png",
          "assets/npc_raw/_ref/9671251e073c4a70a01006e37266d3f5.png"]:
    if not os.path.exists(p): continue
    big,small,q=prep(p)
    name=os.path.basename(p)[:6]
    q.resize((32,32),Image.NEAREST).save(f"assets/npc_raw/_ref/{name}_32.png") if False else None
    q.save(f"assets/npc_raw/_ref/{name}_32.png")
    tiles.append((name,q))

Z=8; cell=32*Z+16
sheet=Image.new("RGB",(cell*len(tiles), cell+8),(235,235,235))
for i,(n,t) in enumerate(tiles):
    sheet.paste(t.resize((32*Z,32*Z),Image.NEAREST),(i*cell+8,8))
sheet.save("assets/npc_raw/_ref/cmp32.png")
print("tiles",[t[0] for t in tiles],"-> cmp32.png",sheet.size)
