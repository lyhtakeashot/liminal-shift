import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
sheet=Image.open("美术资产/主角/Sprite-主角-Sheet.png").convert("RGBA")
f=sheet.crop((9*32,0,10*32,32)); px=f.load()
for y in range(0,16):
    print("%2d "%y + " ".join(("#%02x%02x%02x"%px[x,y][:3] if px[x,y][3] else "  ....  ")[:8] for x in range(24,32)))
