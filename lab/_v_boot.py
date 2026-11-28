import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
from collections import Counter
im=Image.open("assets/npc/w1_a1_1926.png").convert("RGBA"); p=im.load()
c=Counter()
for y in range(42,64):
    for x in range(32):
        r,g,b,a=p[x,y]
        if a>0: c[(r,g,b)]+=1
print("配色（y>=42）:")
for col,n in c.most_common(14):
    r,g,b=col
    tag="SKIN?" if (r>g+18 and r>b+15) else ""
    print(f"  #{r:02x}{g:02x}{b:02x} x{n} {tag}")
print()
print("y=48..58 逐行:")
for y in range(48,59):
    print(f"{y:3d} "+" ".join(f"{p[x,y][0]:02x}{p[x,y][1]:02x}{p[x,y][2]:02x}" if p[x,y][3] else "......" for x in range(14,28)))
