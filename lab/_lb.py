import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image, ImageDraw, ImageFont
rows=[("w1","assets/npc/w1_a1_1926.png"),("w2","assets/npc/w2_a1_1926.png"),
      ("m1","assets/npc/m1_a2_1951.png"),("m2","assets/npc/m2_a4_2001.png"),
      ("w3","assets/npc/w3_a5_2026.png"),("m3","assets/npc/m3_a5_2026.png")]
Z=16
try: font=ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf",26)
except Exception: font=ImageFont.load_default()
W=32*Z+16
c=Image.new("RGB",(len(rows)*W, 64*Z+40),(58,74,58))
d=ImageDraw.Draw(c)
for i,(n,f) in enumerate(rows):
    t=Image.open(f).convert("RGBA").resize((32*Z,64*Z),Image.NEAREST)
    c.paste(t,(i*W+8,0),t)
    d.text((i*W+W//2-14,64*Z+6),n,fill=(240,236,220),font=font)
c.save("lab/_shots/_npc_labeled.png"); print(c.size)
