import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
src=Image.open(r"美术资产/主角/Sprite-主角-Sheet.png").convert("RGBA")
W,H=src.size; N=W//H
def frame(i): return src.crop((i*H,0,(i+1)*H,H))

def build(mode):
    out=Image.new("RGBA",(N*32,64),(0,0,0,0))
    for i in range(N):
        f=frame(i); bb=f.getbbox()
        c=f.crop(bb); w,h=c.size
        if mode=="crop":       # 统一 2 倍，超宽裁掉两侧
            big=c.resize((w*2,h*2),Image.NEAREST)
            if big.size[0]>32:
                o=(big.size[0]-32)//2
                big=big.crop((o,0,o+32,64))
        elif mode=="fit":      # 超高 2 倍，宽度压到 32
            big=c.resize((min(w*2,32),h*2),Image.NEAREST)
        px=(32-big.size[0])//2
        out.alpha_composite(big,(i*32+px,64-big.size[1]))
    return out

for m in ("crop","fit"):
    im=build(m); p=f"lab/_shots/_hero64_{m}.png"; im.save(p); print(m,p,im.size)
# 预览：把 f0(朝下) f4(朝左) f12(朝上) 放大 6 倍并排
for m in ("crop","fit"):
    im=Image.open(f"lab/_shots/_hero64_{m}.png")
    strip=Image.new("RGBA",(3*32,64),(40,40,44,255))
    for k,fi in enumerate((0,4,12)):
        f=im.crop((fi*32,0,fi*32+32,64))
        strip.alpha_composite(f,(k*32,0))
    strip.resize((3*32*6,64*6),Image.NEAREST).save(f"lab/_shots/_hero64_{m}_x6.png")
    print("preview",m)
