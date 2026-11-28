import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
for name,box in [("v_a2_field",(360,250,700,440)),("v_a5_road",(360,250,700,440)),("v_a2_well",(420,180,780,400))]:
    im=Image.open("lab/_shots/%s.png"%name).convert("RGB")
    c=im.crop(box)
    c=c.resize((c.width*4,c.height*4),Image.NEAREST)
    c.save("lab/_shots/_z_%s.png"%name)
    print(name,c.size)
