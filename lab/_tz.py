import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
im=Image.open("lab/_shots/tree_a4_2001.png").convert("RGB")
c=im.crop((470,60,830,330))
c=c.resize((c.width*2,c.height*2),Image.NEAREST)
c.save("lab/_shots/_tree_zoom.png")
print(c.size)
