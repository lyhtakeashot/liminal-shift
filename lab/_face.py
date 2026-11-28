import sys; sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
src=Image.open(r"美术资产/主角/Sprite-主角-Sheet.png").convert("RGBA")
f=src.crop((0,0,32,32))
print("--- face rows 3..9, show raw colors")
seen={}
for y in range(3,10):
    for x in range(8,25):
        p=f.getpixel((x,y))
        if p[3]==0: continue
        seen.setdefault(p,[]).append((x,y))
for p,ps in sorted(seen.items(), key=lambda kv:-len(kv[1])):
    print(p, len(ps), ps[:4])
