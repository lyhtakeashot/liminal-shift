import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
def zoom(src,name,box,s=5):
    im=Image.open(src).convert("RGB").crop(box)
    im=im.resize((im.width*s,im.height*s),Image.NEAREST)
    p=f"lab/_shots/_zoom_{name}.png"; im.save(p); print(p,im.size)
zoom("lab/_shots/shadow_spawn.png","spawn",(590,300,700,410))
zoom("lab/_shots/shadow_in_space.png","in_space",(416,380,526,490))
zoom("lab/_shots/shadow_in_time.png","in_time",(590,300,700,410))
