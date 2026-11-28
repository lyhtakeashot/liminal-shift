import sys, random
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
from PIL import Image
N=512

def poisson_centers(rnd, cells, jitter):
    pts=[]
    for gy in range(cells):
        for gx in range(cells):
            pts.append(((gx+0.5+rnd.uniform(-jitter,jitter))*N/cells,
                        (gy+0.5+rnd.uniform(-jitter,jitter))*N/cells))
    return np.array(pts)

def periodic_noise(N,cells,seed,oct=3):
    r=np.random.default_rng(seed); out=np.zeros((N,N)); amp=1.0; tot=0.0
    for o in range(oct):
        c=cells*(2**o); g=r.random((c,c))
        ys=np.linspace(0,c,N,endpoint=False); xs=np.linspace(0,c,N,endpoint=False)
        y0=np.floor(ys).astype(int); x0=np.floor(xs).astype(int)
        fy=ys-y0; fx=xs-x0; y1=(y0+1)%c; x1=(x0+1)%c
        fy=fy*fy*(3-2*fy); fx=fx*fx*(3-2*fx)
        v00=g[np.ix_(y0,x0)]; v01=g[np.ix_(y0,x1)]; v10=g[np.ix_(y1,x0)]; v11=g[np.ix_(y1,x1)]
        a=v00*(1-fx)[None,:]+v01*fx[None,:]; b=v10*(1-fx)[None,:]+v11*fx[None,:]
        out+=(a*(1-fy)[:,None]+b*fy[:,None])*amp; tot+=amp; amp*=0.5
    return out/tot

yy,xx=np.mgrid[0:N,0:N].astype(np.float64)

def build(cells, seed, ramp, jitter=0.30, crevw=2.0, dark=0.90, extra=0):
    rnd=random.Random(seed); rng=np.random.default_rng(seed)
    pts=poisson_centers(rnd,cells,jitter)
    if extra:
        for _ in range(extra): pts=np.vstack([pts,(rnd.uniform(0,N),rnd.uniform(0,N))])
    warp=periodic_noise(N,4,seed+1,3)
    W=9.0
    best=np.full((N,N),1e9); second=np.full((N,N),1e9); bid=np.zeros((N,N),np.int32)
    bdx=np.zeros((N,N)); bdy=np.zeros((N,N))
    for i,(px,py) in enumerate(pts):
        dx=xx-px+W*(warp-0.5)*2; dy=yy-py+W*(warp-0.5)*2
        dx=np.minimum(np.abs(dx),N-np.abs(dx)); dy=np.minimum(np.abs(dy),N-np.abs(dy))
        d=np.hypot(dx,dy)
        m=d<best
        second=np.where(m,best,second); best=np.where(m,d,best)
        bid=np.where(m,i,bid); bdx=np.where(m,dx,bdx); bdy=np.where(m,dy,bdy)
    edge=second-best
    rmax=np.zeros(len(pts))
    for i in range(len(pts)):
        m=(bid==i)
        if m.any(): rmax[i]=best[m].max()
    rlim=np.maximum(rmax[bid],6.0); t=np.clip(best/rlim,0,1)
    dome=(1.0-0.50*t*t)
    nrm=np.hypot(bdx,bdy)+1e-6
    facing=(-bdx/nrm)*(-0.62)+(-bdy/nrm)*(-0.78)
    shade=np.clip(dome*(0.84+0.28*np.clip(facing,0,1)),0.50,1.20)*dark
    tone=rng.integers(1,len(ramp)-1,size=len(pts))
    base=np.zeros((N,N,3))
    for i in range(len(pts)):
        m=(bid==i); base[m]=ramp[tone[i]]
    img=base*shade[...,None]
    cw=crevw*(0.7+0.6*periodic_noise(N,8,seed+5,2))
    crev=np.clip(1.0-(edge/cw),0,1)[...,None]
    img=img*(1-crev*0.90)+np.array((38,38,40))*(crev*0.90)
    # 内部碎屑（少量、随机、不成簇）
    for _ in range(500):
        x=rnd.randrange(N); y=rnd.randrange(N); w=rnd.choice([1,1,2]); h=1
        d=0.82 if rnd.random()<0.6 else 1.12
        img[y:y+h,x:x+w]=np.clip(img[y:y+h,x:x+w]*d,0,255)
    return Image.fromarray(np.clip(img,0,255).astype(np.uint8),"RGB")

rampA=np.array([(72,74,78),(94,96,100),(118,120,124),(144,146,149),(172,174,176)],float)
rampB=np.array([(62,63,66),(84,85,88),(108,109,112),(133,134,136),(160,161,162)],float)
rampC=np.array([(56,57,60),(78,79,83),(101,102,106),(126,127,130),(152,153,155)],float)

A=build(7,11,rampA,jitter=0.34,crevw=2.0,dark=0.95,extra=45)
B=build(6,23,rampB,jitter=0.16,crevw=1.6,dark=0.92,extra=0)   # 大块 + 直缝 → 岩壁感
C=build(13,37,rampC,jitter=0.40,crevw=1.8,dark=0.90,extra=90)  # 密碎块
for n,im in (("A",A),("B",B),("C",C)):
    im.save(f"lab/_crag_{n}.png")
    print("saved",n)
