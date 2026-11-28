import sys,os,shutil
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
src=Image.open("lab/_sdvref/b00.jpg").convert("RGB")
os.makedirs("lab/_rock32_mine",exist_ok=True)
for i in range(1,5):
    p=f"assets/village/scene/cliff_rock_v{i}.png"
    if os.path.exists(p):
        shutil.copy(p,f"lab/_rock32_mine/v{i}.png")
# 用同一块 SDV 崖面带做参考瓦；四个变体取不同偏移，避免完全同一相位
offs=[(120,420),(124,424),(116,416),(122,432)]
for i,(x,y) in enumerate(offs,1):
    t=src.crop((x,y,x+16,y+16)).resize((32,32),Image.NEAREST)
    t.save(f"assets/village/scene/cliff_rock_v{i}.png")
    print("wrote v%d from (%d,%d)"%(i,x,y))
