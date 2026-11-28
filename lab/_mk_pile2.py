import sys, random, math
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
from PIL import Image
N=512
rnd=random.Random(4242)
img=np.zeros((N,N,3),dtype=np.float64); img[:]=(96,98,102)   # 底：中灰岩，不留黑洞

def stamp(cx,cy,R,fill):
    ph=[rnd.uniform(0,6.28) for _ in range(3)]
    amp=[rnd.uniform(0.06,0.14) for _ in range(3)]
    ks=[rnd.randint(2,4) for _ in range(3)]
    x0=int(cx-R*1.3)-2; x1=int(cx+R*1.3)+2
    y0=int(cy-R*1.3)-2; y1=int(cy+R*1.3)+2
    for iy in range(y0,y1):
        yy=iy%N
        for ix in range(x0,x1):
            dx=ix-cx; dy=iy-cy
            d=math.hypot(dx,dy); th=math.atan2(dy,dx)
            rr=R
            for a,k,p in zip(amp,ks,ph): rr*=(1+a*math.sin(k*th+p))
            if d>rr: continue
            t=(dx*(-0.62)+dy*(-0.78))/max(rr,1.0)
            t=max(-1.0,min(1.0,t))
            f=1.0+0.20*max(0.0,t)-0.16*max(0.0,-t)     # 左上亮一点、右下暗一点
            if d>rr-1.6: f*=0.72                        # 1~2px 描边
            c=tuple(min(255,int(max(0.5,f)*ch)) for ch in fill)
            img[yy,ix%N]=c

# 大岩块为主，互相压盖，填满画面
for k in range(22):
    stamp(rnd.uniform(0,N),rnd.uniform(0,N),rnd.uniform(70,110),(118,120,124))
for k in range(40):
    stamp(rnd.uniform(0,N),rnd.uniform(0,N),rnd.uniform(38,64),(108,110,115))
for k in range(70):
    stamp(rnd.uniform(0,N),rnd.uniform(0,N),rnd.uniform(18,34),(100,102,107))

im=Image.fromarray(np.clip(img,0,255).astype(np.uint8),"RGB")
im.save("lab/_crag_pile2.png")
im.crop((0,0,192,192)).resize((576,576),Image.NEAREST).save("lab/_shots/_pile2_zoom3x.png")
print("ok")
