import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
from collections import Counter
im=Image.open("lab/_shots/v_a2_field.png").convert("RGB")
im.crop((600,90,720,390)).resize((120*5,300*5),Image.NEAREST).save("lab/_shots/_zoom_field3.png")
for cid in ["m1","m2","w1","w2","w3","m3"]:
    g=Image.open(f"assets/npc/{cid}.png").convert("RGBA")
    px=[p[:3] for p in g.getdata() if p[3]>0]
    c=Counter(px).most_common(4)
    print(cid, "opaque=",len(px), c)
