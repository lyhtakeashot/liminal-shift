import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
sheet=Image.open("美术资产/主角/Sprite-主角-Sheet.png").convert("RGBA")
hero=sheet.crop((9*32,0,10*32,32))
w2=Image.open("assets/npc/w2_a1_1926.png").convert("RGBA")
Z=20
c=Image.new("RGB",(32*Z*2+30,64*Z),(58,74,58))
h=hero.resize((32*Z,32*Z),Image.NEAREST); c.paste(h,(0,0),h)
big=w2.resize((32*Z,64*Z),Image.NEAREST); c.paste(big,(32*Z+30,0),big)
c.save("lab/_shots/_hero_vs_w2.png"); print(c.size)
