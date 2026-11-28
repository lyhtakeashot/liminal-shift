import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image, ImageDraw
S=12
ims=[f"assets/npc/{n}.png" for n in ["w1_a1_1926","w2_a1_1926","m2_a4_2001"]]
W=len(ims)*(32*S+16)+16; H=64*S+16
out=Image.new("RGB",(W,H),(60,58,52))
for i,p in enumerate(ims):
    im=Image.open(p).convert("RGBA").resize((32*S,64*S),Image.NEAREST)
    out.paste(im,(16+i*(32*S+16),8),im)
out.save("lab/_shots/_zoom_era3.png")
print(out.size)
