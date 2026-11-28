import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image, ImageDraw
# a2_well 里 m1/m2 在田边？不，m1/m2 锚田 → v_a2_field
im=Image.open(r"lab/_shots/v_a2_field.png").convert("RGB")
print("size",im.size)
# 找 m1/m2：他们在 (4032,448)/(4032,576)，玩家在井边，相机居中玩家 → 可能在画面外
im2=Image.open(r"lab/_shots/v_a2_well.png").convert("RGB")
# 直接裁画面中部 640x360 区域做 2x
for src,tag in [(im2,"well"),(im,"field")]:
    c=src.crop((400,180,880,540)).resize((960,720),Image.NEAREST)
    c.save(f"lab/_shots/_crop_{tag}.png")
    print(tag,"ok")
