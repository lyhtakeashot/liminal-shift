import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
sheet=Image.open(r"美术资产/主角/Sprite-主角-Sheet.png").convert("RGBA")
print("sheet",sheet.size)
bg=(104,116,74)
# 第二行（idx 9..17）与第一行（idx 0..8）各放大 6 倍
for row in (0,1,2,3):
    out=Image.new("RGB",(9*32*6,32*6+20),bg)
    for c in range(9):
        f=sheet.crop(((row*9+c)*32,0,(row*9+c)*32+32,32))
        t=Image.new("RGBA",(32,32),bg+(255,))
        t.alpha_composite(f)
        out.paste(t.convert("RGB").resize((32*6,32*6),Image.NEAREST),(c*32*6,0))
    out.save(r"lab\_shots\_rowof%d.png"%row)
print("rows saved")
# 主色统计（第 9 帧）
f=sheet.crop((9*32,0,10*32,32))
from collections import Counter
cnt=Counter(p for p in f.getdata() if p[3]>200)
for col,n in cnt.most_common(12):
    print(col,n)
