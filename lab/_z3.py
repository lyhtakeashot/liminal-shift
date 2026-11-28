import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
im=Image.open("lab/_shots/cliff_south.png").convert("RGB")
c=im.crop((80,540,560,720))
c=c.resize((c.width*2,c.height*2),Image.NEAREST)
c.save("lab/_shots/_sdv_ingame_zoom.png")
print(c.size)
