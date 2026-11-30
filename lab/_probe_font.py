import os,sys
sys.path.insert(0,"lab")
from PIL import Image
for p in ["C:/Windows/Fonts/msyh.ttc","C:/Windows/Fonts/simhei.ttf"]:
    print(p, os.path.exists(p))
im=Image.open("assets/ui/mapbig_a1_1926.png").convert("RGB")
d={}
for px in im.getdata(): d[px]=d.get(px,0)+1
for col in [(0xcf,0xc4,0xa8),(0xc9,0xa4,0x5c)]:
    print(col, d.get(col,0))
print("top5", sorted(d.items(),key=lambda kv:-kv[1])[:5])
