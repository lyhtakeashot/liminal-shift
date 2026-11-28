import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
im=Image.open(r"lab\_shots\npc_a2_well_close.png").convert("RGB")
print("old spot (640,310)", im.getpixel((640,310)))
print("shifted  (736,310)", im.getpixel((736,310)))
print("shifted  (730,300)", im.getpixel((730,300)))
print("shifted  (742,320)", im.getpixel((742,320)))
im.crop((590,280,800,360)).resize((840,320),Image.NEAREST).save(r"lab\_shots\_zoom_shift.png")
