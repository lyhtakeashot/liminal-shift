import sys, os
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
src=Image.open(r"美术资产/主角/Sprite-主角-Sheet.png").convert("RGBA")
W,H=src.size; N=W//H
out="assets/npc_raw/_ref"; os.makedirs(out,exist_ok=True)

def make(idx, name, size=512):
    f=src.crop((idx*H,0,(idx+1)*H,H))
    bb=f.getbbox()
    f=f.crop(bb)
    w,h=f.size
    side=max(w,h)
    pad=int(side*0.12)
    canvas=Image.new("RGBA",(side+2*pad,side+2*pad),(255,255,255,255))
    canvas.alpha_composite(f,(pad+(side-w)//2, pad+(side-h)//2))
    canvas=canvas.resize((size,size),Image.NEAREST)
    p=os.path.join(out,name)
    canvas.convert("RGB").save(p)
    print(f"frame{idx:2d} bbox={bb} -> {p} {canvas.size}")

# 9 = 第二行第一个：侧身（朝左），最适合当"画风参考"
make(9,"hero_side_512.png")
make(0,"hero_front_512.png")
make(9,"hero_side_1024.png",1024)
