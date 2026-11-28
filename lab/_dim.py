import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
p=r"美术资产/主角/Sprite-主角-Sheet.png"
im=Image.open(p)
print("size",im.size,"mode",im.mode)
