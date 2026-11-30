import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
for name in ("mill_a3_closed","mill_a3_open"):
    im=Image.open(f"lab/_shots/{name}.png").convert("RGB")
    box=(330,50,470,470)
    c=im.crop(box).resize(((box[2]-box[0])*4,(box[3]-box[1])*4),Image.NEAREST)
    out=f"lab/_shots/_zoom_{name}.png"
    c.save(out)
    print(out, c.size)
