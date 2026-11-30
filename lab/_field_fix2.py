import sys,os,shutil,random
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
from collections import Counter

n="field_tiles_l8"; p=f"assets/village/scene/{n}.png"
BK="lab/_tile_backup_ground"; os.makedirs(BK,exist_ok=True)
if not os.path.exists(os.path.join(BK,n+".png")): shutil.copyfile(p, os.path.join(BK,n+".png"))

im=Image.open(p).convert("RGB"); px=im.load()
BANDS=[(121,115,83),(92,86,55),(107,100,64)]
SPECK=[(157,152,128),(87,82,52)]
# 每行主色
rowcol={}
for y in range(32):
    c=Counter(px[x,y] for x in range(32) if px[x,y] in BANDS)
    rowcol[y]=c.most_common(1)[0][0]

# 96x96：每格 = 原图但斑点抹平
S=3; canvas=Image.new("RGB",(96,96))
for cy in range(S):
    for cx in range(S):
        for y in range(32):
            for x in range(32):
                col=px[x,y]
                if col in SPECK: col=rowcol[y]
                canvas.putpixel((cx*32+x, cy*32+y), col)

# 全局随机斑点（避开 2px 外环 ⇒ 外沿仍逐像素干净）
random.seed(1951)
q=canvas.load()
def stamp(count, col):
    placed=0; tries=0
    while placed<count and tries<20000:
        tries+=1
        x=random.randint(2,93); y=random.randint(2,93)
        if q[x,y] in BANDS:
            q[x,y]=col; placed+=1
    return placed
light=stamp(34*9*2, SPECK[0])   # 原每格 32 个浅斑 → 96x96 约 288 个
dark=stamp(28*9*2, SPECK[1])
canvas.save(p)
cols=len({q[x,y] for x in range(96) for y in range(96)})
top=[q[x,0] for x in range(96)]; bot=[q[x,95] for x in range(96)]
lef=[q[0,y] for y in range(96)]; rig=[q[95,y] for y in range(96)]
print(f"{n} -> 96x96 色数={cols} 浅斑={light} 深斑={dark} top==bot={top==bot} left==right={lef==rig}")
