import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
im=Image.open("assets/npc/m1_a2_1951.png").convert("RGBA")
p=im.load()
def cls(r,g,b):
    if b<r-10 and r>90: return "s"   # 暖色=皮肤
    if max(r,g,b)<60: return "#"
    if r>g>b and r-b>25: return "h"  # 发
    return "."
for y in range(0,64,2):
    row=""
    for x in range(32):
        a=p[x,y][3]
        row += " " if a<128 else cls(*p[x,y][:3])
    print("%02d %s"%(y,row))
