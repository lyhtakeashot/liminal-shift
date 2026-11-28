import sys, random
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
from PIL import Image
S=32
RAMP=np.array([(62,64,68),(84,86,91),(108,110,115),(132,134,139),(158,160,164)],float)
CREV=np.array((44,45,49),float)

def make(seed, cells=10, crev_w=1.9):
    rnd=random.Random(seed)
    pts=[(rnd.uniform(0,S),rnd.uniform(0,S)) for _ in range(cells)]
    yy,xx=np.mgrid[0:S,0:S].astype(float)
    d1=np.full((S,S),1e9); d2=np.full((S,S),1e9); idx=np.zeros((S,S),np.int32)
    for i,(px,py) in enumerate(pts):
        dx=np.abs(xx-px); dx=np.minimum(dx,S-dx)
        dy=np.abs(yy-py); dy=np.minimum(dy,S-dy)
        # 方形度量让面更“有棱角”
        d=(dx**2.2+dy**2.2)**(1/2.2)
        m=d<d1
        d2=np.where(m,d1,d2); d1=np.where(m,d,d1); idx=np.where(m,i,idx)
    edge=d2-d1
    crev=(edge<crev_w)
    tone=np.array([rnd.randint(1,3) for _ in pts],dtype=np.int32)
    base=RAMP[tone[idx]].copy()
    # 面内：左上受光 / 右下背光（按到缝的距离分档，硬边）
    up=np.zeros_like(crev); up[1:,:]=crev[:-1,:]
    dn=np.zeros_like(crev); dn[:-1,:]=crev[1:,:]
    lf=np.zeros_like(crev); lf[:,1:]=crev[:,:-1]
    rt=np.zeros_like(crev); rt[:,:-1]=crev[:,1:]
    lit=np.clip(up.astype(int)+lf.astype(int),0,1)
    dark=np.clip(dn.astype(int)+rt.astype(int),0,1)
    base+= (lit*1.35)[...,None]*(RAMP[1]-RAMP[0])
    base-= (dark*1.15)[...,None]*(RAMP[1]-RAMP[0])
    # 面内 2~3px 的第二层明暗（显得有厚度）
    near=np.clip(1.0-(d1/np.maximum(d1.max(),1))*1.3,0,1)
    base+= (near*0.35)[...,None]*(RAMP[1]-RAMP[0])
    img=np.clip(base,0,255)
    img[crev]=CREV
    return Image.fromarray(img.astype(np.uint8),"RGB")

ims=[make(900+i*53, cells=random.Random(i).randint(9,13)) for i in range(8)]
for i,im in enumerate(ims): im.save(f"assets/village/scene/cliff_u{i+1:02d}.png")
sim=Image.new("RGB",(10*S,5*S))
for gy in range(5):
    for gx in range(10):
        sim.paste(ims[(gx*73856093^gy*19349663)%8],(gx*S,gy*S))
sim.resize((sim.width*4,sim.height*4),Image.NEAREST).save("lab/_shots/_u_sim.png")
strip=Image.new("RGB",(8*S,S))
for i,im in enumerate(ims): strip.paste(im,(i*S,0))
strip.resize((strip.width*6,strip.height*6),Image.NEAREST).save("lab/_shots/_u_strip.png")
print("ok")

