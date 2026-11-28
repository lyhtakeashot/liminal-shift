import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image, ImageDraw, ImageFont
items=[("1926 改前","lab/_shots/_w2_old_a1.png"),("1926 改后","assets/npc/w2_a1_1926.png"),
       ("1951 改前","lab/_shots/_w2_old_a2.png"),("1951 改后","assets/npc/w2_a2_1951.png"),
       ("1976 改前","lab/_shots/_w2_old_a3.png"),("1976 改后","assets/npc/w2_a3_1976.png")]
Z=11
font=ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf",22)
W=32*Z+12
c=Image.new("RGB",(len(items)*W,64*Z+32),(58,74,58)); d=ImageDraw.Draw(c)
for i,(n,f) in enumerate(items):
    t=Image.open(f).convert("RGBA").resize((32*Z,64*Z),Image.NEAREST)
    c.paste(t,(i*W+6,0),t)
    d.text((i*W+8,64*Z+4),str(i+1),fill=(240,236,220),font=font)
c.save("lab/_shots/_w2_hair_ba.png"); print(c.size)
