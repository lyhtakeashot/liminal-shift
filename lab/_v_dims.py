import sys,os,glob
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
for p in sorted(glob.glob("assets/npc/*_a*.png")):
    im=Image.open(p); a=sum(1 for px in im.getdata() if px[3]>0)
    print(f"{os.path.basename(p):22s} {im.size} {im.mode} opaque={a}")
