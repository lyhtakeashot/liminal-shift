import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
from collections import Counter
im=Image.open("assets/npc/w2_a1_1926.png").convert("RGBA"); p=im.load()
for y in range(8,22):
    print("%2d "%y+" ".join(("#%02x%02x%02x"%p[x,y][:3]) if p[x,y][3]>0 else "......." for x in range(2,18)))
c=Counter(im.crop((0,0,32,26)).getdata())
print("--- top colors in head ---")
for col,n in c.most_common(10): print(n,col)
