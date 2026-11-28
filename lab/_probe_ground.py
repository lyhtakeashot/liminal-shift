import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
import glob
for p in sorted(glob.glob("assets/village/scene/ground_a*_tiles*.png")):
    im=Image.open(p); print(p, im.size, im.mode)
    # 每个 32x32 瓦的独立哈希，看是不是图集
    w,h=im.size
    print("  tiles:", w//32, "x", h//32)
