import sys
from PIL import Image
sys.stdout.reconfigure(encoding="utf-8")
im = Image.open("lab/_shots/clue_hint_hall.png").convert("RGB")
box = (400, 60, 560, 240)
im.crop(box).resize(((box[2]-box[0])*5, (box[3]-box[1])*5), Image.NEAREST).save("lab/_shots/_zoom_clue.png")
print("ok")
