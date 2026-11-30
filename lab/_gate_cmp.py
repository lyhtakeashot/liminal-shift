import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
for tag,p in [("BACKUP","lab/_shell_backup/a5_base.png"),("NEW","assets/village/houses/shen/a5_base.png")]:
    im=Image.open(p).convert("RGBA"); px=im.load()
    print(tag, im.size, "cell(29,33) 中心=", px[29*32+16, 33*32+16], " 上方(29,32)=", px[29*32+16, 32*32+16])
