import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
for p in ["assets/village/scene/tree_a1.png","assets/village/scene/tree_a2.png","assets/village/scene/tree_a3.png","assets/village/scene/tree_old_4x5.png","美术资产/树/tree.png","美术资产/树/Redtree8.png"]:
    im=Image.open(p); print(f"{p:46s} {im.size} {im.mode}")
