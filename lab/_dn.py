import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
src=Image.open(r"assets\npc_raw\w1_gridB.png").convert("RGB")
w,h=src.size
# 抠白
px=src.load()
for y in range(h):
    for x in range(w):
        r,g,b=px[x,y]
        if r>244 and g>244 and b>244: px[x,y]=(255,0,255)
bb=src.getbbox() if False else None
# 重算 bbox（洋红当透明标记）
xs=[];ys=[]
for y in range(0,h,2):
    for x in range(0,w,2):
        if px[x,y]!=(255,0,255): xs.append(x);ys.append(y)
box=(min(xs),min(ys),max(xs),max(ys))
print("bbox",box)
f=src.crop(box)
out=[]
for mode in ("nearest","box"):
    t=f.resize((32,32), Image.NEAREST if mode=="nearest" else Image.BOX)
    t=t.quantize(colors=14, method=Image.MEDIANCUT).convert("RGB")
    # 洋红→透明
    q=t.load()
    res=Image.new("RGBA",(32,32),(0,0,0,0))
    rp=res.load()
    for y in range(32):
        for x in range(32):
            r,g,b=q[x,y]
            if r>200 and g<80 and b>200: continue
            rp[x,y]=(r,g,b,255)
    bg=(104,116,74);S=8
    tile=Image.new("RGBA",(32*S,32*S),bg+(255,))
    tile.alpha_composite(res.resize((32*S,32*S),Image.NEAREST))
    p=r"lab\_shots\_dn_%s.png"%mode
    tile.convert("RGB").save(p)
    print("->",p)
