import sys, random, math
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
from PIL import Image

N=512
rnd=random.Random(2026)
img=np.zeros((N,N,3),dtype=np.float64); img[:]=(40,41,44)

def stamp(cx,cy,R,fill,lit,dark):
    ph=[rnd.uniform(0,6.28) for _ in range(3)]
    amp=[rnd.uniform(0.10,0.20) for _ in range(3)]
    ks=[rnd.randint(2,4) for _ in range(3)]
    x0=int(cx-R*1.4)-3; x1=int(cx+R*1.4)+3
    y0=int(cy-R*1.4)-3; y1=int(cy+R*1.4)+3
    for iy in range(y0,y1):
        yy=iy%N
        for ix in range(x0,x1):
            dx=ix-cx; dy=iy-cy
            d=math.hypot(dx,dy); th=math.atan2(dy,dx)
            rr=R
            for a,k,p in zip(amp,ks,ph): rr*=(1+a*math.sin(k*th+p))
            if d>rr: continue
            if d>rr-2.2:
                c=dark
            else:
                t=(dx*(-0.6)+dy*(-0.8))/max(rr,1.0)
                t=max(-1.0,min(1.0,t))
                f=lit if t>0 else (1.0+0.30*t)
                if isinstance(f,tuple): f=1.0+ (f[0]-1.0)*max(0.0,t)
                c=tuple(min(255,int(max(0.35,min(1.28,f))*ch)) for ch in fill)
            img[yy,ix%N]=c

for k in range(26):
    stamp(rnd.uniform(0,N),rnd.uniform(0,N),rnd.uniform(34,58),(112,114,118),1.18,(58,58,62))
for k in range(70):
    stamp(rnd.uniform(0,N),rnd.uniform(0,N),rnd.uniform(16,30),(96,98,102),1.20,(52,52,56))
for k in range(120):
    stamp(rnd.uniform(0,N),rnd.uniform(0,N),rnd.uniform(8,16),(84,86,90),1.22,(46,46,50))

im=Image.fromarray(np.clip(img,0,255).astype(np.uint8),"RGB")
im.save("lab/_crag_pile.png")
im.crop((0,0,192,192)).resize((576,576),Image.NEAREST).save("lab/_shots/_pile_zoom3x.png")
print("ok")
