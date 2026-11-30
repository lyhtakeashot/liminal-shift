import sys,os,shutil
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image

NAMES=["ground_a1_tiles","ground_a2_tiles","ground_a3_tiles","ground_a4_tiles_l8","ground_a5_tiles_l8"]
SRC="assets/village/scene"
BK="lab/_tile_backup_ground"
os.makedirs(BK,exist_ok=True)

# D4 群 8 个变换（四边全同 ⇒ 任意变换仍无缝）
def T(im,k):
    if k==0: return im
    if k==1: return im.transpose(Image.ROTATE_90)
    if k==2: return im.transpose(Image.ROTATE_180)
    if k==3: return im.transpose(Image.ROTATE_270)
    if k==4: return im.transpose(Image.FLIP_LEFT_RIGHT)
    if k==5: return im.transpose(Image.FLIP_TOP_BOTTOM)
    if k==6: return im.transpose(Image.FLIP_LEFT_RIGHT).transpose(Image.ROTATE_90)
    return im.transpose(Image.FLIP_TOP_BOTTOM).transpose(Image.ROTATE_90)

# 每帧一张 3x3 排布表：相邻格不用同一朝向，且整体不用"全镜像"套路
PATS=[
 [0,1,4, 2,6,3, 5,7,1],
 [3,0,5, 7,2,6, 1,4,0],
 [6,5,1, 0,7,2, 4,3,5],
 [2,4,0, 5,1,7, 3,6,2],
 [7,2,3, 1,4,0, 6,5,7],
]

for f,n in enumerate(NAMES):
    p=os.path.join(SRC,n+".png")
    src=Image.open(p)
    mode=src.mode
    im=src.convert("RGBA")
    if im.size!=(32,32): print("SKIP size",n,im.size); continue
    shutil.copyfile(p, os.path.join(BK,n+".png"))
    sheet=Image.new("RGBA",(96,96),(0,0,0,0))
    for c in range(9):
        k=PATS[f][c]
        sheet.paste(T(im,k),( (c%3)*32, (c//3)*32 ))
    out=sheet.convert(mode if mode!="P" else "RGB")
    out.save(p)
    # 复核：整体四边仍全同、96%32==0
    px=out.convert("RGB").load()
    top=[px[x,0] for x in range(96)]; bot=[px[x,95] for x in range(96)]
    lef=[px[0,y] for y in range(96)]; rig=[px[95,y] for y in range(96)]
    print(f"{n:22s} 96x96 top==bot={top==bot} left==right={lef==rig} 色数={len({px[x,y] for x in range(96) for y in range(96)})}")
