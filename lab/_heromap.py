import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
src=Image.open(r"美术资产/主角/Sprite-主角-Sheet.png").convert("RGBA")
f=src.crop((9*32,0,10*32,32))
# 29 色按亮度排序，给每个不透明色一个字符
cols={}
for y in range(32):
    for x in range(32):
        p=f.getpixel((x,y))
        if p[3]>127: cols[p[:3]]=0
order=sorted(cols, key=lambda c:0.299*c[0]+0.587*c[1]+0.114*c[2])
chars="0123456789abcdefghijklmnopqrstuvwxyzABCD"
m={c:chars[i] for i,c in enumerate(order)}
print("PALETTE (dark->light):")
for i,c in enumerate(order):
    print(" %s #%02x%02x%02x"%(chars[i],*c))
print()
print("   0         1         2         3")
print("   0123456789012345678901234567890 1")
for y in range(32):
    row=""
    for x in range(32):
        p=f.getpixel((x,y))
        row += m[p[:3]] if p[3]>127 else "."
    print("%2d %s"%(y,row))
