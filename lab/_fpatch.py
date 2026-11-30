import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
for n in ["field_patch_tiles","field_a3"]:
    im=Image.open(f"assets/village/scene/{n}.png")
    print(n, im.size, im.mode)
im=Image.open("assets/village/scene/field_patch_tiles.png").convert("RGBA")
im.crop((0,0,128,128)).resize((512,512),Image.NEAREST).save("lab/_shots/_fieldpatch_zoom.png")
