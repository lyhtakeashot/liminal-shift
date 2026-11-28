import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
# F 版：保留闪长岩的"浅底 + 密集碎斑"结构，但把中性灰拉进本作的暖色系、压暗到地面的亮度带
# 目标：亮度 p50 ≈ 112（地面 104~113），饱和度 ≈ 0.26，色相偏暖（R>G>B）
for i in range(1,5):
    im=Image.open("assets/village/scene/cliff_rock_dio%d.png"%i).convert("RGB")
    px=im.load()
    W,H=im.size
    for y in range(H):
        for x in range(W):
            r,g,b=px[x,y]
            # 去饱和一点 + 往暖棕偏
            lum=0.299*r+0.587*g+0.114*b
            v=lum*0.98
            nr=v*1.00+14; ng=v*0.955+9; nb=v*0.84+2
            px[x,y]=(max(0,min(255,int(nr))),max(0,min(255,int(ng))),max(0,min(255,int(nb))))
    im.save("assets/village/scene/cliff_rock_F%d.png"%i)
    im.save("assets/village/scene/cliff_rock_v%d.png"%i)
g=Image.open("assets/village/scene/ground_a1_tiles.png").convert("RGB")
gt=Image.new("RGB",(256,256))
for yy in range(0,256,32):
    for xx in range(0,256,32):
        gt.paste(g,(xx,yy))
dio=Image.open("assets/village/scene/cliff_rock_dio1.png")
f=Image.open("assets/village/scene/cliff_rock_F1.png")
sdv=Image.open("assets/village/scene/cliff_rock_sdv1.png")
strip=Image.new("RGB",(256*4,256))
strip.paste(gt,(0,0)); strip.paste(dio.crop((64,64,320,320)),(256,0))
strip.paste(sdv.crop((64,64,320,320)),(512,0)); strip.paste(f.crop((64,64,320,320)),(768,0))
strip.save("lab/_shots/cliff_ref_styles.png")
print("OK F")
