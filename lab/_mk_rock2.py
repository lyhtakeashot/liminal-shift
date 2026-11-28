import sys, random
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
from PIL import Image
S=32
RAMP=np.array([(58,60,62),(78,80,83),(100,102,105),(124,126,128),(150,152,152),(176,177,175)],float)
CREV=np.array((40,41,44),float)

def make(seed, cells, crev_w, light=1.5):
    rnd=random.Random(seed)
    pts=[(rnd.uniform(0,S),rnd.uniform(0,S)) for _ in range(cells)]
    yy,xx=np.mgrid[0:S,0:S].astype(float)
    d1=np.full((S,S),1e9); d2=np.full((S,S),1e9); idx=np.zeros((S,S),np.int32)
    for i,(px,py) in enumerate(pts):
        dx=np.abs(xx-px); dx=np.minimum(dx,S-dx)
        dy=np.abs(yy-py); dy=np.minimum(dy,S-dy)
        d=(dx**1.7+dy**1.7)**(1/1.7)
        m=d<d1
        d2=np.where(m,d1,d2); d1=np.where(m,d,d1); idx=np.where(m,i,idx)
    crev=(d2-d1)<crev_w
    tone=np.array([rnd.randint(1,4) for _ in pts],dtype=np.int32)
    base=RAMP[tone[idx]].copy()
    up=np.zeros_like(crev); up[1:,:]=crev[:-1,:]
    dn=np.zeros_like(crev); dn[:-1,:]=crev[1:,:]
    lf=np.zeros_like(crev); lf[:,1:]=crev[:,:-1]
    rt=np.zeros_like(crev); rt[:,:-1]=crev[:,1:]
    lit=np.clip(up.astype(np.int32)+lf.astype(np.int32),0,1)
    drk=np.clip(dn.astype(np.int32)+rt.astype(np.int32),0,1)
    base+= (lit*light)[...,None]*(RAMP[4]-RAMP[3])
    base-= (drk*(light*0.85))[...,None]*(RAMP[4]-RAMP[3])
    img=np.clip(base,0,255); img[crev]=CREV
    return Image.fromarray(img.astype(np.uint8),"RGB")

def tiled(ims, w, h):
    out=Image.new("RGB",(w,h))
    for gy in range(h//S+1):
        for gx in range(w//S+1):
            out.paste(ims[(gx*7+gy*13)%len(ims)],(gx*S,gy*S))
    return out

sets={
 "A_big":  lambda i: make(1200+i*37, cells=4,  crev_w=1.15, light=1.6),
 "B_mid":  lambda i: make(2200+i*37, cells=7,  crev_w=1.05, light=1.4),
}
for name,f in sets.items():
    ims=[f(i) for i in range(6)]
    for i,im in enumerate(ims): im.save(f"lab/_shots/rock_{name}_{i+1}.png")
    band=tiled(ims,1280,96)
    band.save(f"lab/_shots/_rock_{name}_band.png")
    band.resize((1280*2,96*2),Image.NEAREST).save(f"lab/_shots/_rock_{name}_band2x.png")
cmp=Image.new("RGB",(1280,96*2*2+24),(20,20,20))
a=Image.open("lab/_shots/_rock_A_big_band2x.png"); b=Image.open("lab/_shots/_rock_B_mid_band2x.png")
cmp.paste(a,(0,0)); cmp.paste(b,(0,200))
cmp.save("lab/_shots/_rock_AB.png")
print("ok")
