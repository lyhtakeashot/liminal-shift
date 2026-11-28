import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
im=Image.open("assets/npc/w2_a1_1926.png").convert("RGBA")
c=Image.new("RGB",(32,20),(58,74,58))
c.paste(im.crop((0,0,32,20)),(0,0),im.crop((0,0,32,20)))
c.resize((32*22,20*22),Image.NEAREST).save("lab/_shots/_w2_head_new.png")
# 主角对照（帧9，镜像成朝左）
sh=Image.open("美术资产/主角/Sprite-主角-Sheet.png").convert("RGBA")
f=sh.crop((9*32,0,10*32,32)).transpose(Image.FLIP_LEFT_RIGHT)
bg=Image.new("RGB",(32,32),(58,74,58)); bg.paste(f,(0,0),f)
bg.resize((32*22,32*22),Image.NEAREST).save("lab/_shots/_hero_head_ref.png")
print("ok")
