import sys
from collections import Counter
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
im=Image.open(r"美术资产/主角/Sprite-主角-Sheet.png").convert("RGBA")
f=im.crop((9*32,0,10*32,32))
p=f.load()
print("head region (y0..13) colors:")
c=Counter()
for y in range(0,14):
    for x in range(32):
        if p[x,y][3]>0: c[p[x,y][:3]]+=1
for col,n in c.most_common(): print(f"  {col} x{n}")
print("\nrows y5..10 ascii (x 10..24):")
for y in range(4,11):
    row=""
    for x in range(10,25):
        r,g,b,a=p[x,y]
        row += "." if a==0 else ("#" if (r<80 and g<70) else ("E" if (r>150 and b>110 and g<120) else ("s" if r>200 else "o")))
    print(f" y{y}: {row}")
