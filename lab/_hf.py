import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
ids=[("hero","美术资产/主角/Sprite-主角-Sheet.png",9)]
rows=[("w1","assets/npc/w1_a1_1926.png"),("w2","assets/npc/w2_a1_1926.png"),
      ("m1","assets/npc/m1_a2_1951.png"),("m2","assets/npc/m2_a4_2001.png"),
      ("w3","assets/npc/w3_a5_2026.png"),("m3","assets/npc/m3_a5_2026.png")]
Z=14
sheet=Image.open("美术资产/主角/Sprite-主角-Sheet.png").convert("RGBA").crop((9*32,0,10*32,32))
tiles=[sheet]+[Image.open(f).convert("RGBA") for _,f in rows]
c=Image.new("RGB",(len(tiles)*(32*Z+8),64*Z),(58,74,58))
for i,t in enumerate(tiles):
    w,h=t.size
    t=t.resize((w*Z,h*Z),Image.NEAREST)
    c.paste(t,(i*(32*Z+8),64*Z-h*Z),t)
c.save("lab/_shots/_horn_fixed.png"); print(c.size)
