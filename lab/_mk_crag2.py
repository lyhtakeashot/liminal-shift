import sys, random
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
from PIL import Image

N=512
rnd=random.Random(11); rng=np.random.default_rng(11)

def periodic_noise(N, cells, seed, octaves=3):
    r=np.random.default_rng(seed)
    out=np.zeros((N,N),dtype=np.float64)
    amp=1.0; tot=0.0
    for o in range(octaves):
        c=cells*(2**o)
        g=r.random((c,c))
        # 周期双线性插值
        ys=np.linspace(0,c,N,endpoint=False)
        xs=np.linspace(0,c,N,endpoint=False)
        y0=np.floor(ys).astype(int); x0=np.floor(xs).astype(int)
        fy=ys-y0; fx=xs-x0
        y1=(y0+1)%c; x1=(x0+1)%c
        fy=fy*fy*(3-2*fy); fx=fx*fx*(3-2*fx)
        v00=g[np.ix_(y0,x0)]; v01=g[np.ix_(y0,x1)]
        v10=g[np.ix_(y1,x0)]; v11=g[np.ix_(y1,x1)]
        a=v00*(1-fx)[None,:]+v01*fx[None,:]
        b=v10*(1-fx)[None,:]+v11*fx[None,:]
        out+=(a*(1-fy)[:,None]+b*fy[:,None])*amp
        tot+=amp; amp*=0.5
    return out/tot

warp = periodic_noise(N,4,101,3)   # 扰动场：让石缝弯曲
GS=7
pts=[]
for gy in range(GS):
    for gx in range(GS):
        # 大小不一：网格点随机偏移 + 少量额外小石
        jitter=0.34
        cx=(gx+0.5+rnd.uniform(-jitter,jitter))*N/GS
        cy=(gy+0.5+rnd.uniform(-jitter,jitter))*N/GS
        pts.append((cx,cy))
for _ in range(46):  # 碎石
    pts.append((rnd.uniform(0,N),rnd.uniform(0,N)))
pts=np.array(pts)
# 碎石靠近已有种子则丢弃（简单去重）
keep=[pts[0]]
for p in pts[1:]:
    d=np.abs(np.array(keep)-p); d=np.minimum(d,N-d)
    if np.min(np.hypot(d[:,0],d[:,1]))>18: keep.append(p)
pts=np.array(keep)

yy,xx=np.mgrid[0:N,0:N].astype(np.float64)
W=warp*10.0      # 10px 扰动
best=np.full((N,N),1e9); second=np.full((N,N),1e9); bid=np.zeros((N,N),np.int32); bdx=np.zeros((N,N)); bdy=np.zeros((N,N))
for i,(px,py) in enumerate(pts):
    dx=xx-px+W*(warp-0.5)*2; dy=yy-py+W*(warp-0.5)*2
    dx=np.minimum(np.abs(dx),N-np.abs(dx)); dy=np.minimum(np.abs(dy),N-np.abs(dy))
    d=np.hypot(dx,dy)
    m=d<best
    second=np.where(m,best,second); best=np.where(m,d,best)
    bid=np.where(m,i,bid); bdx=np.where(m,dx,bdx); bdy=np.where(m,dy,bdy)
edge=second-best
print("cells",len(pts))

# 半径归一 → 穹顶体积
rmax=np.zeros(len(pts))
for i in range(len(pts)):
    m=(bid==i)
    if m.any(): rmax[i]=best[m].max()
rlim=np.maximum(rmax[bid],6.0)
t=np.clip(best/rlim,0,1)
dome=1.0-0.55*t*t                     # 中心亮，边缘暗（平缓）
# 统一光源：左上亮
nrm=np.hypot(bdx,bdy)+1e-6
lx=-bdx/nrm; ly=-bdy/nrm
lightdir=(-0.62,-0.78)
facing=lx*lightdir[0]+ly*lightdir[1]
lit=0.86+0.26*np.clip(facing,0,1)
shade=dome*lit
shade=np.clip(shade,0.55,1.22)

# 5 阶冷灰
RAMP=np.array([(86,89,93),(108,111,115),(131,134,138),(158,160,163),(186,188,190)],dtype=np.float64)
tone=rng.integers(1,4,size=len(pts))
base=np.zeros((N,N,3))
for i in range(len(pts)):
    m=(bid==i)
    base[m]=RAMP[tone[i]]
img=base*shade[...,None]

# 石缝：宽 1.4~3.4px（噪声调制），深色 + 缝内侧一道高光
cw=1.4+2.0*periodic_noise(N,8,77,2)
crev=np.clip(1.0-(edge/cw),0,1)[...,None]
img=img*(1-crev*0.88)+np.array((44,44,46))*(crev*0.88)

# 石块内部碎屑：小块暗斑/亮斑
n=900
for _ in range(n):
    x=rnd.randrange(N); y=rnd.randrange(N)
    w=rnd.choice([1,1,2,2,3]); h=rnd.choice([1,1,2,2])
    dark=rnd.random()<0.62
    d=0.80 if dark else 1.14
    ys=slice(y,y+h); xs=slice(x,x+w)
    img[ys,xs]=np.clip(img[ys,xs]*d,0,255)

# 量化到 4 阶，压成像素画的语言（避免连续渐变）
lum=img.mean(axis=2,keepdims=True)
q=np.round(lum/16.0)*16.0
img=np.clip(img+(q-lum),0,255)

im=Image.fromarray(img.astype(np.uint8),"RGB")
im.save("assets/village/scene/cliff_crag.png")
im.crop((0,0,192,192)).resize((576,576),Image.NEAREST).save("lab/_shots/_crag2_zoom3x.png")
t2=Image.new("RGB",(512*2,512*2))
for a in range(2):
    for b in range(2): t2.paste(im,(a*512,b*512))
t2.save("lab/_shots/_crag2_tiled.png")
print("done")
