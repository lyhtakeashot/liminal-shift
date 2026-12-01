import sys
from PIL import Image
sys.stdout.reconfigure(encoding="utf-8")
names=["tree_a1","tree_a2","tree_a3","tree_a4","tree_a5"]
ims=[Image.open(f"assets/village/scene/{n}.png").convert("RGBA") for n in names]
# 统一放大到 256 高并排
scaled=[i.resize((int(i.width*256/i.height),256),Image.NEAREST) for i in ims]
pad=16
W=sum(s.width for s in scaled)+pad*(len(scaled)+1)
sheet=Image.new("RGBA",(W,256+pad*2),(40,40,40,255))
x=pad
for s in scaled:
    sheet.alpha_composite(s,(x,pad)); x+=s.width+pad
sheet.save("lab/_shots/_tree_all_zoom.png")
print("OK")
