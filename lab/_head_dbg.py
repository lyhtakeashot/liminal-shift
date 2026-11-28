import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
ids=["w2_a1_1926","w1_a1_1926","m2_a2_1951"]
Z=16
ims=[Image.open(f"assets/npc/{i}.png").convert("RGBA") for i in ids]
canvas=Image.new("RGB",(32*Z*len(ims)+20*(len(ims)-1),64*Z),(58,74,58))
for k,im in enumerate(ims):
    big=im.resize((32*Z,64*Z),Image.NEAREST)
    canvas.paste(big,(k*(32*Z+20),0),big)
canvas.save("lab/_shots/_head_dbg.png")
print("ok",canvas.size)
# 打印 w2_a1_1926 头部每行的不透明像素范围
im=ims[0]
px=im.load()
for y in range(0,20):
    xs=[x for x in range(32) if px[x,y][3]>0]
    print(y, (min(xs),max(xs),len(xs)) if xs else None)
