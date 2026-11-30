import sys,shutil,os
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
BK="lab/_tile_backup_ground"; os.makedirs(BK,exist_ok=True)
JOBS={
 "road_tiles_l8":   ((73,56,32),   (126,100,64)),
 "road_a5_tiles_l8":((18,29,39),   (72,71,66)),
}
for n,(dark,new) in JOBS.items():
    p=f"assets/village/scene/{n}.png"
    im=Image.open(p).convert("RGB"); px=im.load()
    shutil.copyfile(p, os.path.join(BK,n+".png"))
    hit=0
    for x in range(32):
        for y in range(32):
            if px[x,y]==dark:
                px[x,y]=new; hit+=1
    im.save(p)
    cols=len({px[x,y] for x in range(32) for y in range(32)})
    print(f"{n:20s} 改 {hit} 像素 → {new}  色数={cols}")
