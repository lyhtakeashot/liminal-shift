import sys, importlib.util
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
for f in ("assets/npc/w1_a1_1926.png","assets/npc/w2_a1_1926.png"):
    im=Image.open(f).convert("RGBA"); px=im.load()
    print("==",f)
    for y in range(6,16):
        row=""
        for x in range(0,7):
            p=px[x,y]
            row += "......" if p[3]==0 else "#%02x%02x%02x"%p[:3]
        print(" y%2d %s"%(y,row))
