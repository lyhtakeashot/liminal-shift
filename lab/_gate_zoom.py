import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
for tag,p in [("B","lab/_shell_backup/a5_base.png"),("N","assets/village/houses/shen/a5_base.png")]:
    im=Image.open(p).convert("RGB")
    c=im.crop((25*32,30*32,35*32,35*32)).resize((320*2,160*2),Image.NEAREST)
    c.save(f"lab/_shots/_gate_{tag}.png")
    print(tag,"ok",c.size)
# 并排
a=Image.open("lab/_shots/_gate_B.png"); b=Image.open("lab/_shots/_gate_N.png")
out=Image.new("RGB",(a.width, a.height*2+8),(20,20,20)); out.paste(a,(0,0)); out.paste(b,(0,a.height+8))
out.save("lab/_shots/_gate_cmp.png")
