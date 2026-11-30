import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
for n in ["ground_a1_tiles","ground_a2_tiles","ground_a3_tiles","ground_a4_tiles_l8","ground_a5_tiles_l8"]:
    im=Image.open(f"assets/village/scene/{n}.png").convert("RGB"); px=im.load()
    top=[px[x,0] for x in range(32)]; bot=[px[x,31] for x in range(32)]
    lef=[px[0,y] for y in range(32)]; rig=[px[31,y] for y in range(32)]
    same_tb = top==bot; same_lr = lef==rig
    allsame = same_tb and same_lr and top==lef
    cols=len({px[x,y] for x in range(32) for y in range(32)})
    print(f"{n:22s} top==bot={same_tb} left==right={same_lr} 四边全同={allsame} 色数={cols}")
