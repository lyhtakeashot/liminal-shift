import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
for n in ["a1","a2","a3","a4","a5"]:
    im=Image.open(f"assets/village/scene/tree_{n}.png").convert("RGBA")
    w,h=im.size; bb=im.getbbox()
    print(f"tree_{n}.png canvas={w}x{h} bbox={bb} -> 可见 {bb[2]-bb[0]}x{bb[3]-bb[1]}")
