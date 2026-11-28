import sys, os, glob
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
for p in sorted(glob.glob("assets/npc_raw/_ref/*.png")):
    im=Image.open(p)
    print(f"{os.path.basename(p):45s} {str(im.size):14s} {os.path.getmtime(p):.0f}")
