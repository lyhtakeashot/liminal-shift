import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
Z=22
c=Image.new("RGB",(32*Z*3+40,64*Z),(58,74,58))
for i,f in enumerate(("assets/npc/w1_a1_1926.png","assets/npc/w2_a1_1926.png","assets/npc/w3_a5_2026.png")):
    im=Image.open(f).convert("RGBA").resize((32*Z,64*Z),Image.NEAREST)
    c.paste(im,(i*(32*Z+20),0),im)
c.save("lab/_shots/_horn_after.png"); print(c.size)
