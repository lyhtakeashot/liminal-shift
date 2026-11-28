import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
w2=Image.open("assets/npc/w2_a1_1926.png").convert("RGBA")
sh=Image.open("美术资产/主角/Sprite-主角-Sheet.png").convert("RGBA")
hero=sh.crop((9*32,0,10*32,32)).transpose(Image.FLIP_LEFT_RIGHT).resize((32,64),Image.NEAREST)
c=Image.new("RGB",(200,90),(58,74,58))
# 1x
c.paste(hero,(6,10),hero); c.paste(w2,(46,10),w2)
# 2x
h2=hero.resize((64,128),Image.NEAREST); w2b=w2.resize((64,128),Image.NEAREST)
c2=Image.new("RGB",(200,150),(58,74,58))
c2.paste(h2,(10,10),h2); c2.paste(w2b,(90,10),w2b)
c.save("lab/_shots/_w2_1x.png"); c2.save("lab/_shots/_w2_2x.png")
print("ok")
