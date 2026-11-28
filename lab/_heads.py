import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
ids=["m1_a2_1951","m2_a2_1951","m3_a5_2026","w1_a2_1951"]
Z=14
out=Image.new("RGB",(32*Z*len(ids), 34*Z),(245,243,236))
for i,n in enumerate(ids):
    im=Image.open("assets/npc/%s.png"%n).convert("RGBA")
    head=im.crop((0,0,32,34)).resize((32*Z,34*Z),Image.NEAREST)
    out.paste(head,(i*32*Z,0),head)
out.save("lab/_shots/_heads14x.png"); print(out.size)
