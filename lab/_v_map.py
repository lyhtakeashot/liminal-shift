import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
SKIN={(238,193,156),(225,162,143),(158,112,99),(170,102,93)}
HI={(213,200,170),(236,236,227),(242,227,201)}
for name in ["w1_a1_1926","m2_a4_2001"]:
    im=Image.open(f"assets/npc/{name}.png").convert("RGBA"); p=im.load()
    print("=====",name)
    print("    "+"".join(str(x%10) for x in range(32)))
    for y in range(0,64):
        row=""
        for x in range(32):
            r,g,b,a=p[x,y]
            if a==0: row+="."
            elif (r,g,b) in SKIN: row+="S"
            elif (r,g,b) in HI: row+="H"
            else: row+="#"
        print(f"{y:3d} {row}")
