import sys, random
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
from PIL import Image
S=32
STONE=[(72,75,80),(94,97,102),(116,119,124),(139,142,146),(163,166,169)]
CREV=(46,47,51)

def blob(cx,cy,r):
    yy,xx=np.mgrid[0:S,0:S]
    dx=(xx-cx)/r; dy=(yy-cy)/r
    return (np.abs(dx)**2.6+np.abs(dy)**2.6)<=1.0

def make(seed):
    rnd=random.Random(seed)
    img=np.zeros((S,S,3),np.uint8)
    img[:]=STONE[rnd.randint(1,2)]          # 底岩
    masks=[]
    n=rnd.randint(2,3)
    for _ in range(n):
        cx=rnd.uniform(6,S-6); cy=rnd.uniform(6,S-6); r=rnd.uniform(6,11)
        m=blob(cx,cy,r)
        # 再加两个小圆让它不规整
        for _ in range(2):
            m|=blob(cx+rnd.uniform(-r*0.5,r*0.5), cy+rnd.uniform(-r*0.5,r*0.5), r*rnd.uniform(0.45,0.7))
        masks.append((m,cx,cy,r))
    # 从后往前画，后画的盖前面的
    for m,cx,cy,r in masks:
        top=m.copy()
        for dy in range(S):
            pass
        ys,xs=np.where(m)
        if len(ys)==0: continue
        y0,y1=ys.min(),ys.max()
        h=max(1,y1-y0+1)
        for y in range(y0,y1+1):
            f=(y-y0)/h
            tone = 3 if f<0.30 else (2 if f<0.62 else 1)   # 上亮下暗，硬分档
            row=m[y]
            img[y,row]=STONE[min(4,tone)]
        # 顶上一行高光
        img[y0,m[y0]]=STONE[4]
        # 底部一行压暗
        img[y1,m[y1]]=STONE[1]
    # 缝：所有 mask 的外轮廓 → 1px 深色
    allm=np.zeros((S,S),bool)
    for m,_,_,_ in masks: allm|=m
    d=np.zeros_like(allm)
    d[1:,:]|=allm[:-1,:]; d[:-1,:]|=allm[1:,:]; d[:,1:]|=allm[:,:-1]; d[:,:-1]|=allm[:,1:]
    edge=d&~allm
    img[edge]=CREV
    # 方块四周留 1px 缝，平铺时读成裂缝
    img[0,:]=CREV; img[-1,:]=CREV; img[:,0]=CREV; img[:,-1]=CREV
    return Image.fromarray(img,"RGB")

ims=[make(500+i*91) for i in range(8)]
for i,im in enumerate(ims): im.save(f"assets/village/scene/cliff_t{i+1:02d}.png")
sim=Image.new("RGB",(10*S,5*S))
for gy in range(5):
    for gx in range(10):
        sim.paste(ims[(gx*73856093^gy*19349663)%8],(gx*S,gy*S))
sim.resize((sim.width*4,sim.height*4),Image.NEAREST).save("lab/_shots/_t32b_sim.png")
strip=Image.new("RGB",(8*S,S))
for i,im in enumerate(ims): strip.paste(im,(i*S,0))
strip.resize((strip.width*6,strip.height*6),Image.NEAREST).save("lab/_shots/_t32b_strip.png")
print("ok")
