import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image, ImageDraw
files=["kezhuo_2x1","heiban_4x1","jiangtai_4x1","kechengbiao_2x1","paodao_1x1","changdeng_wide_3x1","rongyubang_1x3"]
imgs=[]
for f in files:
    im=Image.open(f"assets/village/props2/{f}.png").convert("RGBA")
    imgs.append((f,im))
Z=6
W=sum(im.width*Z+16 for _,im in imgs)+16
H=max(im.height*Z for _,im in imgs)+40
sheet=Image.new("RGB",(W,H),(40,42,46))
d=ImageDraw.Draw(sheet)
x=8
for name,im in imgs:
    bg=Image.new("RGBA",im.size,(70,72,76,255)); bg.alpha_composite(im)
    bg=bg.resize((im.width*Z,im.height*Z),Image.NEAREST)
    sheet.paste(bg.convert("RGB"),(x,8))
    d.text((x,im.height*Z+12),name,fill=(230,230,230))
    x+=im.width*Z+16
sheet.save("lab/_shots/_school_props_zoom.png")
print("OK", sheet.size)
