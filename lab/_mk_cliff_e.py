import sys, random, math
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image

N=512
T=[(86,78,63),(96,87,70),(106,96,78),(116,105,85),(126,114,92),(136,124,100)]
HI=(148,136,110); LO=(66,60,47)

src=Image.open("lab/_shots/cliff_cand_D1.png").convert("RGB")

def fracture(im, seed):
    rnd=random.Random(seed)
    px=im.load()
    for _ in range(46):
        x0=rnd.randrange(N); y0=rnd.randrange(N)
        ang=rnd.uniform(-1.15,1.15)          # 主要近竖直，夹一些斜的
        ln=rnd.randint(50,190)
        dx=math.sin(ang); dy=math.cos(ang)
        for i in range(ln):
            if rnd.random()<0.16: continue
            x=int(x0+dx*i)%N; y=int(y0+dy*i)%N
            px[x,y]=LO
            xh=int(x0+dx*i-dy*1.6)%N; yh=int(y0+dy*i+dx*1.6)%N
            if rnd.random()<0.75:
                r,g,b=px[xh,yh]
                px[xh,yh]=(min(255,r+14),min(255,g+13),min(255,b+11))
    return im

outs=[]
for i in range(4):
    im=src.copy() if i==0 else Image.open("lab/_shots/cliff_cand_D%d.png"%(i+1)).convert("RGB")
    im=src.copy()
    im=fracture(im, 7717+i*97)
    im.save("assets/village/scene/cliff_rock_v%d.png"%(i+1))
    outs.append(im)

g=Image.open("assets/village/scene/ground_a1_tiles.png").convert("RGB")
gt=Image.new("RGB",(256,256))
for yy in range(0,256,32):
    for xx in range(0,256,32):
        gt.paste(g,(xx,yy))
strip=Image.new("RGB",(256*4,256))
strip.paste(gt,(0,0))
strip.paste(outs[0].crop((64,64,320,320)),(256,0))
strip.paste(outs[0].crop((100,100,228,228)).resize((256,256),Image.NEAREST),(512,0))
combo=Image.new("RGB",(512,512))
combo.paste(outs[0],(0,0)); combo.paste(outs[1],(256,0))
combo.paste(outs[2],(0,256)); combo.paste(outs[3],(256,256))
strip.paste(combo.crop((96,96,416,416)).resize((256,256)),(768,0))
strip.save("lab/_shots/cliff_style_E.png")
print("OK E")
