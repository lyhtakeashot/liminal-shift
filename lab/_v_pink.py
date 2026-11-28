import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
im=Image.open("assets/npc/w1_a1_1926.png").convert("RGBA")
W,H=im.size
px=im.load()
# 找偏粉/偏红的像素
hits=[]
for y in range(H):
    for x in range(W):
        r,g,b,a=px[x,y]
        if a>0 and r>g+25 and r>b+15:
            hits.append((x,y,(r,g,b)))
print("pink-ish count:",len(hits))
for h in hits[:40]: print(h)
# 也看看源图同位置
src=Image.open("assets/npc/w1.png").convert("RGBA")
print("--- src w1.png same coords ---")
sp=src.load()
for x,y,c in hits[:12]:
    print((x,y),"src=",sp[x,y],"era=",c)
