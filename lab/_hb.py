import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
pairs=[("lab/_tmp/w2_old.png","assets/npc/w2_a1_1926.png"),("lab/_tmp/w1_old.png","assets/npc/w1_a1_1926.png")]
Z=18
c=Image.new("RGB",(32*Z*4+60,64*Z),(58,74,58))
for k,(a,b) in enumerate(pairs):
    for j,p in enumerate((a,b)):
        im=Image.open(p).convert("RGBA").resize((32*Z,64*Z),Image.NEAREST)
        c.paste(im,(k*(2*32*Z+40)+j*32*Z,0),im)
c.save("lab/_shots/_horn_before_after.png"); print(c.size)
