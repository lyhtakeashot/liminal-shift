import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
for p in ["_ref/art/A1_1926/lu_house.png","_ref/art/A1_1926/zhou_house.png","_ref/art/A4_2001/zheng_a4.png","_ref/art/A1_1926/shen_a1.png"]:
    im=Image.open(p); print(p, im.size, "cells", im.size[0]//32, im.size[1]//32)
