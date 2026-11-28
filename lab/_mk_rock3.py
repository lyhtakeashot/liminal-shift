import sys, random
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
from PIL import Image
S=32
g=np.asarray(Image.open("assets/village/scene/ground_a4_tiles_l8.png").convert("RGB")).astype(float)
lum=g@np.array([0.299,0.587,0.114])
lo,hi=np.percentile(lum,3),np.percentile(lum,97)
t=(lum-lo)/max(hi-lo,1e-6)          # 0..1 保留原笔触节奏
def rock(seed, base_lo=86, base_hi=146, strata=True, dark=0.0):
    rnd=random.Random(seed)
    v=base_lo+t*(base_hi-base_lo)
    # 轻微偏冷的灰，不做纯灰
    out=np.stack([v*1.00, v*1.01, v*1.04],axis=-1)
    if strata:
        for y0 in range(rnd.randint(0,3), S, rnd.randint(8,11)):
            out[y0,:,:]*=0.80
            out[min(S-1,y0+1),:,:]*=0.93
    out*= (1.0-dark)
    return np.clip(out,0,255).astype(np.uint8)

imsC=[rock(300+i) for i in range(6)]
imsD=[rock(400+i,dark=0.06) for i in range(6)]
def tiled(ims,w,h):
    o=Image.new("RGB",(w,h))
    for gy in range(h//S+1):
        for gx in range(w//S+1): o.paste(Image.fromarray(ims[(gx*7+gy*13)%len(ims)],"RGB"),(gx*S,gy*S))
    return o
for i,a in enumerate(imsC): Image.fromarray(a,"RGB").save(f"lab/_shots/rock_C_{i+1}.png")
for i,a in enumerate(imsD): Image.fromarray(a,"RGB").save(f"lab/_shots/rock_D_{i+1}.png")
bands=[tiled(imsC,1280,96), tiled(imsD,1280,96)]
ground=Image.new("RGB",(1280,96))
for gy in range(3):
    for gx in range(40): ground.paste(Image.open("assets/village/scene/ground_a4_tiles_l8.png"),(gx*S,gy*S))
rows=[ground]+bands
sheet=Image.new("RGB",(1280*2,(96*3+16)*2),(18,18,18))
labels=["ground_a4","rock C (ground-derived)","rock D (darker)"]
from PIL import ImageDraw
d=ImageDraw.Draw(sheet)
for i,(r,lab) in enumerate(zip(rows,labels)):
    big=r.resize((1280*2,96*2),Image.NEAREST)
    sheet.paste(big,(0,i*(96*2+16)))
    d.text((8,i*(96*2+16)+4),lab,(255,220,120))
sheet.save("lab/_shots/_rock_CD.png")
print("ok")
