import sys, math, random
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
from PIL import Image

N=512
rng=np.random.default_rng(20261128)
rnd=random.Random(7)

# --- 种子（环形点阵，保证无缝）---
GS=8                      # 8x8 网格 → 64 块，单块约 64px
pts=[]
for gy in range(GS):
    for gx in range(GS):
        cx=(gx+0.5+rnd.uniform(-0.30,0.30))*N/GS
        cy=(gy+0.5+rnd.uniform(-0.30,0.30))*N/GS
        pts.append((cx,cy))
pts=np.array(pts,dtype=np.float64)

yy,xx=np.mgrid[0:N,0:N].astype(np.float64)
best=np.full((N,N),1e9); second=np.full((N,N),1e9); best_id=np.zeros((N,N),dtype=np.int32)
for i,(px,py) in enumerate(pts):
    # 环形距离
    dx=np.abs(xx-px); dx=np.minimum(dx,N-dx)
    dy=np.abs(yy-py); dy=np.minimum(dy,N-dy)
    d=np.sqrt(dx*dx+dy*dy)
    m=d<best
    second=np.where(m,best,second)
    best=np.where(m,d,best)
    best_id=np.where(m,i,best_id).astype(np.int32)
edge=second-best

# --- 每块基色：5 阶冷灰石 ---
RAMP=[(78,80,84),(102,104,108),(127,129,132),(152,154,156),(180,182,182)]
cell_tone=np.array([rnd.randint(0,4) for _ in pts])
base=np.zeros((N,N,3),dtype=np.float64)
for i in range(len(pts)):
    m=(best_id==i)
    c=RAMP[cell_tone[i]]
    base[m]=c

# --- 球面凸起：离种子越近越亮，靠边压暗（做出“一坨石头”）---
R=np.maximum(best,1e-6)
bulge=np.clip(1.0-(R/ (N/GS*0.9)),0.0,1.0)      # 中心 1 → 边缘 0
shade=0.72+0.42*bulge                            # 0.72 ~ 1.14
base*=shade[...,None]

# --- 光源：左上亮、右下暗 ---
gx=np.gradient(best)[1]; gy=np.gradient(best)[0]
light=np.clip(-(gx*0.8+gy*0.8)*3.0,-0.35,0.35)
base*= (1.0+light)[...,None]

# --- 石缝：边缘 2.2px 深色 ---
crev=np.clip(1.0-(edge/2.6),0.0,1.0)[...,None]
CREV=np.array((46,45,46),dtype=np.float64)
img=base*(1-crev*0.85)+CREV*(crev*0.85)

# --- 极轻的颗粒（只在块内，幅度 2）---
grain=rng.integers(-2,3,size=(N,N,1)).astype(np.float64)
img=np.clip(img+grain,0,255)

im=Image.fromarray(img.astype(np.uint8),"RGB")
im.save("assets/village/scene/cliff_crag.png")

# 平铺自检 2x2
t=Image.new("RGB",(N*2,N*2))
for a in range(2):
    for b in range(2):
        t.paste(im,(a*N,b*N))
t.save("lab/_shots/_crag_tiled2x2.png")
# 放大对照
im.crop((0,0,192,192)).resize((576,576),Image.NEAREST).save("lab/_shots/_crag_zoom3x.png")
print("ok", im.size)
