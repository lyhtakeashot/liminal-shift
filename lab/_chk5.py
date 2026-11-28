import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
im=Image.open(r"assets\npc\w1.png")
print("ink png", im.size, im.mode, "opaque", sum(1 for p in im.convert("RGBA").getdata() if p[3]>127))
