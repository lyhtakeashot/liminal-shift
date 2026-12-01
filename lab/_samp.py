import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
im = Image.open("lab/_shots/tree_a5_2026.png").convert("RGB")
W,H = im.size
print("size", W, H)
pts = [(400,300),(500,255),(640,160),(700,300),(360,430),(820,430),(640,470),(300,200),(950,600),(200,120)]
for p in pts:
    print(p, im.getpixel(p))
# top colors of the beige-looking region rows
from collections import Counter
c = Counter()
for y in range(0,H,2):
    for x in range(0,W,2):
        c[im.getpixel((x,y))] += 1
print("top12", c.most_common(12))
