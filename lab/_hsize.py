import sys,glob,os
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
pats=["assets/village/houses/*.png","assets/village/*.png","assets/world/*.png"]
seen=set()
for p in pats:
    for f in sorted(glob.glob(p))[:12]:
        if f in seen: continue
        seen.add(f)
        try:
            im=Image.open(f); print(f"{os.path.basename(f):44s} {im.size[0]}x{im.size[1]}  = {im.size[0]//32}x{im.size[1]//32} 格")
        except Exception as e: print(f,"ERR",e)
