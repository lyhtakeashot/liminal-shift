import sys, random
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
S=32
RAMP=[(74,77,82),(96,99,104),(120,123,128),(146,149,153),(172,175,178)]
DARK=(44,45,49)

def tile(seed):
    rnd=random.Random(seed)
    px=[[None]*S for _ in range(S)]
    # 1) 底：中灰岩，带 2px 级斑驳（不是渐变）
    base=RAMP[rnd.randint(1,3)]
    for y in range(S):
        for x in range(S):
            v=base
            if rnd.random()<0.10: v=tuple(min(255,c+rnd.choice([-8,-6,6,8])) for c in base)
            px[y][x]=v
    # 2) 3~4 个平坦岩块：不规则整数多边形，硬边
    for _ in range(rnd.randint(3,4)):
        cx=rnd.randint(4,S-5); cy=rnd.randint(4,S-5)
        r=rnd.randint(5,10)
        lvl=rnd.choice([1,2,3])
        pts=[]
        n=rnd.randint(5,7)
        import math
        for i in range(n):
            a=2*math.pi*i/n+rnd.uniform(-0.25,0.25)
            rr=r*rnd.uniform(0.62,1.0)
            pts.append((cx+round(math.cos(a)*rr), cy+round(math.sin(a)*rr)))
        # 扫描线填充（整数，硬边）
        ys=[p[1] for p in pts]; y0,y1=max(0,min(ys)),min(S-1,max(ys))
        n_=len(pts)
        for y in range(y0,y1+1):
            xs=[]
            for i in range(n_):
                x1,yy1=pts[i]; x2,yy2=pts[(i+1)%n_]
                if (yy1<=y<yy2) or (yy2<=y<yy1):
                    t=(y-yy1)/(yy2-yy1)
                    xs.append(x1+(x2-x1)*t)
            if not xs: continue
            xa,xb=int(round(min(xs))),int(round(max(xs)))
            for x in range(max(0,xa),min(S-1,xb)+1):
                # 左上亮、右下暗：按块内相对位置分三档
                if y<cy-1 and x<cx+1: c=RAMP[min(4,lvl+1)]
                elif y>cy+2 or x>cx+3: c=RAMP[max(0,lvl-1)]
                else: c=RAMP[lvl]
                px[y][x]=c
        # 3) 描边：块的外轮廓压 1px 深色（只压相邻空处/浅处的边）
        for y in range(max(0,y0-1),min(S-1,y1+1)):
            for x in range(max(0,min([p[0] for p in pts])-1),min(S-1,max([p[0] for p in pts])+1)):
                if px[y][x] in [RAMP[lvl],RAMP[min(4,lvl+1)],RAMP[max(0,lvl-1)]]:
                    nb=[px[max(0,y+dy)][max(0,x+dx)] for dy,dx in ((-1,0),(1,0),(0,-1),(0,1))]
                    if any(v not in (RAMP[lvl],RAMP[min(4,lvl+1)],RAMP[max(0,lvl-1)]) for v in nb):
                        px[y][x]=DARK
    # 4) 抖动：在两阶交界撒棋盘格，去掉“平涂块”的塑料感
    for y in range(S):
        for x in range(S):
            c=px[y][x]
            if c in RAMP[1:4] and rnd.random()<0.18:
                i=RAMP.index(c)
                px[y][x]=RAMP[i-1] if (x+y)%2==0 else RAMP[min(4,i+1)]
    return px

def save(px,path):
    im=Image.new("RGB",(S,S))
    im.putdata([px[y][x] for y in range(S) for x in range(S)])
    im.save(path); return im

ims=[]
for i in range(8):
    px=tile(1000+i*37)
    ims.append(save(px,f"assets/village/scene/cliff_t{i+1:02d}.png"))
# 预览：8 张并排 + 每张 6× 放大
prev=Image.new("RGB",(8*S, S),(20,20,20))
for i,im in enumerate(ims): prev.paste(im,(i*S,0))
prev=prev.resize((prev.width*6,prev.height*6),Image.NEAREST)
prev.save("lab/_shots/_t32_strip.png")
# 平铺模拟：按格哈希铺 10x5
import random as R
sim=Image.new("RGB",(10*S,5*S))
rr=R.Random(9)
for gy in range(5):
    for gx in range(10):
        sim.paste(ims[(gx*73856093 ^ gy*19349663)%8],(gx*S,gy*S))
sim.resize((sim.width*4,sim.height*4),Image.NEAREST).save("lab/_shots/_t32_sim.png")
print("ok")
