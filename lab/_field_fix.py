import sys,os,shutil
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image

# 1) 田地瓦：检查无缝性
n="field_tiles_l8"; p=f"assets/village/scene/{n}.png"
im=Image.open(p).convert("RGB"); px=im.load()
top=[px[x,0] for x in range(32)]; bot=[px[x,31] for x in range(32)]
lef=[px[0,y] for y in range(32)]; rig=[px[31,y] for y in range(32)]
print(f"{n} top==bot={top==bot} left==right={lef==rig} 四边全同={top==bot and lef==rig and top==lef}")
if not (top==bot and lef==rig and top==lef):
    print("SKIP 非四边全同，不能做 D4 超瓦"); sys.exit(0)

# 2) 软化田地高对比斑点（向基色靠 45%）
base=(121,115,83)
def soften(c,ratio=0.45):
    return tuple(int(round(c[i]+(base[i]-c[i])*ratio)) for i in range(3))
remap={}
for x in range(32):
    for y in range(32):
        c=px[x,y]
        if c in [(157,152,128),(87,82,52)]:
            if c not in remap: remap[c]=soften(c)
            px[x,y]=remap[c]
print("软化:",remap)

# 3) 3x3 超瓦
BK="lab/_tile_backup_ground"; os.makedirs(BK,exist_ok=True)
shutil.copyfile(p, os.path.join(BK,n+".png"))
def T(i,k):
    if k==0: return i
    if k==1: return i.transpose(Image.ROTATE_90)
    if k==2: return i.transpose(Image.ROTATE_180)
    if k==3: return i.transpose(Image.ROTATE_270)
    if k==4: return i.transpose(Image.FLIP_LEFT_RIGHT)
    if k==5: return i.transpose(Image.FLIP_TOP_BOTTOM)
    if k==6: return i.transpose(Image.FLIP_LEFT_RIGHT).transpose(Image.ROTATE_90)
    return i.transpose(Image.FLIP_TOP_BOTTOM).transpose(Image.ROTATE_90)
PATS=[3,0,5, 7,2,6, 1,4,0]
sheet=Image.new("RGB",(96,96),(0,0,0))
for c in range(9):
    sheet.paste(T(im,PATS[c]),((c%3)*32,(c//3)*32))
sheet.save(p)
q=sheet.load()
print(f"{n} -> 96x96 色数={len({q[x,y] for x in range(96) for y in range(96)})} top==bot={[q[x,0] for x in range(96)]==[q[x,95] for x in range(96)]}")

# 4) 马路中间色斑点再压一档（降低路面上的规则麻点）
for rn,old,new in [("road_tiles_l8",(135,108,71),(139,111,70)),("road_a5_tiles_l8",(80,81,78),(84,84,79))]:
    rp=f"assets/village/scene/{rn}.png"
    ri=Image.open(rp).convert("RGB"); rq=ri.load()
    hit=0
    for x in range(32):
        for y in range(32):
            if rq[x,y]==old: rq[x,y]=new; hit+=1
    ri.save(rp)
    print(f"{rn} 软化 {hit} 像素")
