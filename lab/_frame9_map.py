import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
im=Image.open(r"美术资产/主角/Sprite-主角-Sheet.png").convert("RGBA").crop((9*32,0,10*32,32))
p=im.load()
HAIR={(47,38,26),(72,53,27),(88,69,47),(106,76,54),(132,112,86),(167,145,120),(193,177,143)}
CLOTH={(61,61,60),(74,74,74),(100,100,99),(125,125,124),(149,149,148),(197,197,194)}
SHIRT={(213,200,170),(236,236,227),(242,227,201)}
GOLD={(176,134,24),(205,160,76),(236,220,128)}
SKIN={(238,193,156),(225,162,143),(158,112,99),(170,102,93)}
def cls(c):
    r,g,b,a=c
    if a==0: return "."
    t=(r,g,b)
    if t==(94,26,52) or t==(198,125,156): return "E"
    if t in HAIR: return "H"
    if t in SKIN: return "S"
    if t in CLOTH: return "C"
    if t in SHIRT: return "W"
    if t in GOLD: return "G"
    return "?"
print("    "+"".join(str(x%10) for x in range(32)))
for y in range(32):
    print(f"{y:3d} "+"".join(cls(p[x,y]) for x in range(32)))
