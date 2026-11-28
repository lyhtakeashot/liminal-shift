import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
TAN={(166,156,132),(184,184,177),(188,177,156)}
bad=0
for cid in ("w1","w2","m1","m2","w3","m3"):
    for fid in ("a1_1926","a2_1951","a3_1976","a4_2001","a5_2026"):
        f=f"assets/npc/{cid}_{fid}.png"
        try: im=Image.open(f).convert("RGBA")
        except FileNotFoundError: continue
        px=im.load(); hit=0
        for y in range(0,26):
            for x in range(im.width):
                p=px[x,y]
                if p[3]>0 and p[:3] in TAN: hit+=1
        if hit: bad+=1; print(f"  HORN {f} x{hit}")
print(f"HORN_FILES={bad}")
