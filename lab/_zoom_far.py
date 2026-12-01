import sys
from PIL import Image
sys.stdout.reconfigure(encoding="utf-8")
im = Image.open("lab/_shots/clue_hint_far.png").convert("RGB")
box = (400, 60, 640, 300)
im.crop(box).resize(((box[2]-box[0])*4, (box[3]-box[1])*4), Image.NEAREST).save("lab/_shots/_zoom_far.png")
print("ok")
