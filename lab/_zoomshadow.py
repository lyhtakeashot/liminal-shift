import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
im=Image.open(r"lab/_shots/shadow_npc_space.png").convert("RGB")
for name,box in [("a_center",(560,280,720,440)),("b_right",(830,230,990,430))]:
    c=im.crop(box)
    c=c.resize((c.width*4,c.height*4),Image.NEAREST)
    p=f"lab/_shots/_zoom_{name}.png"
    c.save(p); print(p,c.size)
