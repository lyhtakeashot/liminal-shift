import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
for tag,p in [("BACKUP","lab/_shell_backup/a5_base.png"),("NEW","assets/village/houses/shen/a5_base.png")]:
    im=Image.open(p).convert("RGB"); px=im.load()
    print(tag, im.size, "cell(29,33)@y=(34*32+16)=", px[29*32+16, 34*32+16])
for tag,p in [("B","lab/_shell_backup/a5_base.png"),("N","assets/village/houses/shen/a5_base.png")]:
    im=Image.open(p).convert("RGB")
    c=im.crop((24*32,31*32,35*32,37*32)).resize((352*2,192*2),Image.NEAREST)
    c.save(f"lab/_shots/_gate2_{tag}.png")
a=Image.open("lab/_shots/_gate2_B.png"); b=Image.open("lab/_shots/_gate2_N.png")
out=Image.new("RGB",(a.width,a.height*2+8),(20,20,20)); out.paste(a,(0,0)); out.paste(b,(0,a.height+8)); out.save("lab/_shots/_gate2_cmp.png")
print("cmp ok")
