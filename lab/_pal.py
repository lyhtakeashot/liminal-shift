import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
from collections import Counter
sheet=Image.open(r"美术资产/主角/Sprite-主角-Sheet.png").convert("RGBA")
f=sheet.crop((9*32,0,10*32,32))
cnt=Counter(p for p in f.getdata() if p[3]>0)
print("colors:",len(cnt))
for col,n in cnt.most_common(30):
    print(col,n)
