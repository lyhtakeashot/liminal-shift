import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
im=Image.open("lab/_shots/corner_sw_now.png")
c=im.crop((180,520,620,720)).resize((440*3,200*3),Image.NEAREST)
c.save("lab/_shots/_zoom_sw_corner.png")
im2=Image.open("lab/_shots/corner_se_low_now.png")
c2=im2.crop((760,280,1280,560)).resize((520*2,280*2),Image.NEAREST)
c2.save("lab/_shots/_zoom_se_corner.png")
print("ok")
