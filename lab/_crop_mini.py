import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
for name in ["mini_hud_a1","mini_hud_a5"]:
    im=Image.open(f"lab/_shots/{name}.png")
    box=(1070,18,1280,200)
    im.crop(box).resize(((box[2]-box[0])*3,(box[3]-box[1])*3),Image.NEAREST).save(f"lab/_shots/_zoom_{name}.png")
    print("zoom",name)
