import sys, random
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
M=128; SCALE=4
T=[(98,88,70),(110,99,78),(123,111,88),(136,123,98),(149,135,108)]

def make(seed):
    rnd=random.Random(seed)
    g=[[0.0]*M for _ in range(M)]
    for _ in range(10):
        cx=rnd.randrange(M); cy=rnd.randrange(M); rad=rnd.randint(14,34)
        sgn=rnd.choice((-1,1))
        for dy in range(-rad,rad+1):
            y=(cy+dy)%M; span=int((rad*rad-dy*dy)**0.5)
            if span<=0: continue
            for dx in range(-span,span+1):
                x=(cx+dx)%M
                g[y][x]+=sgn*(1.0-(dx*dx+dy*dy)/float(rad*rad))*0.55
    for y in range(M):
        for x in range(M):
            g[y][x]+=rnd.uniform(-1.15,1.15)
    q=[[max(0,min(4,int(round(2+g[y][x]*1.15)))) for x in range(M)] for y in range(M)]
    # 一遍众数滤波：团簇 2~3 格（屏幕 8~12px），不再糊成大花
    out=[[0]*M for _ in range(M)]
    for y in range(M):
        for x in range(M):
            cnt={}
            for dy in (-1,0,1):
                for dx in (-1,0,1):
                    v=q[(y+dy)%M][(x+dx)%M]; cnt[v]=cnt.get(v,0)+1
            out[y][x]=max(cnt.items(),key=lambda kv:kv[1])[0]
    q=out
    # 手绘感的单格碎斑：暗 9%、亮 4%
    for _ in range(int(M*M*0.09)):
        x=rnd.randrange(M); y=rnd.randrange(M); q[y][x]=max(0,q[y][x]-1)
    for _ in range(int(M*M*0.04)):
        x=rnd.randrange(M); y=rnd.randrange(M); q[y][x]=min(4,q[y][x]+1)
    # 少量断续裂缝
    for _ in range(10):
        x=rnd.randrange(M); y=rnd.randrange(M); ln=rnd.randint(8,26)
        for i in range(ln):
            if rnd.random()<0.35: continue
            xx=(x+rnd.choice((-1,0,0)))%M; yy=(y+i)%M
            q[yy][xx]=0
    im=Image.new("RGB",(M,M)); px=im.load()
    for y in range(M):
        for x in range(M): px[x,y]=T[q[y][x]]
    return im.resize((M*SCALE,M*SCALE),Image.NEAREST)

for i in range(1,5):
    im=make(20261128+i*613)
    im.save("assets/village/scene/cliff_rock_g%d.png"%i)
    im.save("assets/village/scene/cliff_rock_v%d.png"%i)
g0=Image.open("assets/village/scene/ground_a1_tiles.png").convert("RGB")
gt=Image.new("RGB",(256,256))
for yy in range(0,256,32):
    for xx in range(0,256,32): gt.paste(g0,(xx,yy))
gg=Image.open("assets/village/scene/cliff_rock_g1.png")
strip=Image.new("RGB",(256*4,256))
strip.paste(gt,(0,0))
strip.paste(gg.crop((128,128,384,384)),(256,0))
strip.paste(gg.crop((128,128,192,192)).resize((256,256),Image.NEAREST),(512,0))
combo=Image.new("RGB",(1024,1024))
for k in range(4):
    combo.paste(Image.open("assets/village/scene/cliff_rock_g%d.png"%(k+1)),((k%2)*512,(k//2)*512))
strip.paste(combo.crop((200,200,456,456)),(768,0))
strip.save("lab/_shots/cliff_style_G.png")
print("OK G2")
