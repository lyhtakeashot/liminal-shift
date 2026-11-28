import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image, ImageDraw
Z=8
rows=[("PLAYER", r"美术资产/主角/Sprite-主角-Sheet-64.png", 9, 32),
      ("m1 1951", r"assets/npc/m1_a2_1951.png", 0, 32),
      ("m1 2001", r"assets/npc/m1_a4_2001.png", 0, 32),
      ("m2 1951", r"assets/npc/m2_a2_1951.png", 0, 32),
      ("m2 2001", r"assets/npc/m2_a4_2001.png", 0, 32),
      ("m3 2026", r"assets/npc/m3_a5_2026.png", 0, 32)]
tiles=[]
for name,path,idx,fw in rows:
    im=Image.open(path).convert("RGBA")
    t=im.crop((idx*fw,0,(idx+1)*fw,im.size[1]))
    t=t.resize((t.size[0]*Z, t.size[1]*Z), Image.NEAREST)
    bg=Image.new("RGBA",(t.size[0]+16,t.size[1]+30),(120,132,96,255))
    bg.alpha_composite(t,(8,8))
    ImageDraw.Draw(bg).text((6,bg.size[1]-16),name,fill=(255,255,255))
    tiles.append(bg)
W=sum(t.size[0] for t in tiles); H=max(t.size[1] for t in tiles)
out=Image.new("RGBA",(W,H),(120,132,96,255)); x=0
for t in tiles: out.alpha_composite(t,(x,0)); x+=t.size[0]
out.convert("RGB").save(r"lab/_shots/_male_strip.png"); print(out.size)
