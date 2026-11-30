import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
def zoom(src,name,box,s=6):
    im=Image.open(src).convert("RGB").crop(box)
    im=im.resize((im.width*s,im.height*s),Image.NEAREST)
    p=f"lab/_shots/_zoom_{name}.png"; im.save(p); print(p,im.size)
zoom("lab/_shots/shadow_in_time.png","time_c",(615,335,665,385))
zoom("lab/_shots/shadow_in_space.png","space_c",(441,415,491,465))
