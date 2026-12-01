import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
for n in ["tree_a1","tree_a2","tree_a3"]:
    im=Image.open(f"assets/village/scene/{n}.png").convert("RGBA")
    bb=im.getbbox()
    w,h=im.size
    print(f"{n}: canvas={w}x{h} bbox={bb} vis={bb[2]-bb[0]}x{bb[3]-bb[1]}")
