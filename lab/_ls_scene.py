import sys,glob,os
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
files=sorted(glob.glob("assets/village/scene/*.png"))
for f in files:
    im=Image.open(f)
    print(f"{os.path.basename(f):38s} {im.size[0]}x{im.size[1]} {im.mode}")
