import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
im=Image.open("lab/_shots/v_a2_well.png"); print(im.size)
c=im.crop((420,140,860,520)); c=c.resize((c.width*2,c.height*2),Image.NEAREST)
c.save("lab/_shots/_ingame_w2.png"); print(c.size)
