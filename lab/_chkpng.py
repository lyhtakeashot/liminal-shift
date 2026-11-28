import sys; sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
im=Image.open(r"assets/npc/w1.png")
print(im.mode, im.size)
px=im.convert("RGBA").load()
print("corner", px[0,0], "center", px[16,20])
alphas=[px[x,y][3] for y in range(32) for x in range(32)]
print("alpha min/max", min(alphas), max(alphas), "opaque", sum(1 for a in alphas if a>0))
print("modes of ref:", Image.open(r"assets/npc_raw/_ref/v5_w1_32_ink.png").mode)
