import sys,random,json
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
S=32
def lerp(a,b,t): return a+(b-a)*t
def make(seed):
    rnd=random.Random(seed)
    G=5; g=[[rnd.random() for _ in range(G+1)] for _ in range(G+1)]
    def field(x,y):
        fx=(x+0.5)/S*G; fy=(y+0.5)/S*G
        ix=int(fx); iy=int(fy); tx=fx-ix; ty=fy-iy
        v=lerp(lerp(g[iy][ix],g[iy][ix+1],tx),lerp(g[iy+1][ix],g[iy+1][ix+1],tx),ty)
        return v
    im=Image.new("RGB",(S,S))
    px=im.load()
    for y in range(S):
        for x in range(S):
            v=126.0+(field(x,y)-0.5)*16.0
            q=int((v-118)//4)          # 5 档
            base=118+q*4
            r=rnd.random()
            if r<0.06: base-=8         # 暗斑 1px
            elif r<0.09: base+=8       # 亮斑 1px
            base=max(108,min(146,base))
            px[x,y]=(base,base-2,base-6)
    return im
for i in range(1,5):
    make(100+i).save(f"assets/village/scene/cliff_rock_v{i}.png")
big=Image.new("RGB",(S*8,S*6))
for bx in range(8):
    for by in range(6):
        big.paste(make(100+((bx*7+by*13)%4)+1),(bx*S,by*S))
big.resize((S*8*4,S*6*4),Image.NEAREST).save("lab/_shots/_flat_tiled4x.png")
big.save("lab/_shots/_flat_tiled.png")
print("OK flat tiles")
