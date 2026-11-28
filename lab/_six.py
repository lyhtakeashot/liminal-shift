import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image, ImageDraw, ImageFont
rows=[("w1","assets/npc/w1_a1_1926.png"),("w2","assets/npc/w2_a1_1926.png"),
      ("m1","assets/npc/m1_a2_1951.png"),("m2","assets/npc/m2_a4_2001.png"),
      ("w3","assets/npc/w3_a5_2026.png"),("m3","assets/npc/m3_a5_2026.png")]
Z=12
font=ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf",24)
W=32*Z+10
c=Image.new("RGB",(len(rows)*W,64*Z+34),(58,74,58)); d=ImageDraw.Draw(c)
for i,(n,f) in enumerate(rows):
    t=Image.open(f).convert("RGBA").resize((32*Z,64*Z),Image.NEAREST)
    c.paste(t,(i*W+5,0),t); d.text((i*W+W//2-12,64*Z+4),n,fill=(240,236,220),font=font)
c.save("lab/_shots/_six_after.png"); print(c.size)
