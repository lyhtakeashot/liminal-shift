import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
src=Image.open(r"美术资产/主角/Sprite-主角-Sheet.png").convert("RGBA")
W,H=src.size; N=W//H
GROUPS=[[0,1,2,3],[4,5,6,7],[8,9,10,11],[12,13,14,15],
        list(range(16,21)),list(range(21,26)),list(range(26,31)),list(range(31,36))]
def frame(i): return src.crop((i*H,0,(i+1)*H,H))
# 每组算自己的横向系数，组内一致 ⇒ 走起来不会左右抽动
fac=[0.0]*N
for g in GROUPS:
    mx=max(frame(i).getbbox()[2]-frame(i).getbbox()[0] for i in g)
    fx=min(2.0,32.0/mx)
    for i in g: fac[i]=fx
out=Image.new("RGBA",(N*32,64),(0,0,0,0))
for i in range(N):
    f=frame(i); bb=f.getbbox(); c=f.crop(bb); w,h=c.size
    tw=max(1,int(round(w*fac[i]))); 
    big=c.resize((tw,h*2),Image.NEAREST)
    if big.size[0]>32: big=big.crop(((big.size[0]-32)//2,0,(big.size[0]-32)//2+32,64))
    out.alpha_composite(big,(i*32+(32-big.size[0])//2,64-big.size[1]))
out.save("lab/_shots/_hero64_groupfit.png")
print("groupfit ok",out.size,[f"{fac[i]:.2f}" for i in (0,4,8,12,16,21,26,31)])
strip=Image.new("RGBA",(3*32,64),(40,40,44,255))
for k,fi in enumerate((0,4,12)):
    strip.alpha_composite(out.crop((fi*32,0,fi*32+32,64)),(k*32,0))
strip.resize((3*32*6,64*6),Image.NEAREST).save("lab/_shots/_hero64_groupfit_x6.png")
print("preview ok")
