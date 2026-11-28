import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
src=Image.open(r"美术资产/主角/Sprite-主角-Sheet.png").convert("RGBA")
f=src.crop((9*32,0,10*32,32))
cols={}
SYM="abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
out=[]
for y in range(32):
    row=""
    for x in range(32):
        p=f.getpixel((x,y))
        if p[3]<128: row+="."; continue
        c=p[:3]
        if c not in cols: cols[c]=SYM[len(cols)]
        row+=cols[c]
    out.append(row)
print("\n".join(out))
print("---palette---")
for c,s in sorted(cols.items(), key=lambda kv:kv[1]):
    print(s, "#%02X%02X%02X"%c, "n=%d"%sum(1 for y in range(32) for x in range(32) if f.getpixel((x,y))[3]>=128 and f.getpixel((x,y))[:3]==c))
