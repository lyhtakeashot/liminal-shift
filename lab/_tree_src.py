import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
import hashlib,os
files=["assets/village/scene/tree_a1.png","assets/village/scene/tree_a2.png","assets/village/scene/tree_a3.png","美术资产/树/tree.png","美术资产/树/Redtree8.png"]
for p in files:
    im=Image.open(p).convert("RGBA")
    print(f"{p:44s} {im.size} colors={len(set(im.getdata()))} md5={hashlib.md5(open(p,'rb').read()).hexdigest()[:8]}")
# 缩小比对：把 tree.png 缩到 32px 后看是否与某一张吻合
src=Image.open("美术资产/树/tree.png").convert("RGBA")
for s in (64,128,192):
    r=src.resize((s,s),Image.NEAREST)
    a=Image.open(f"assets/village/scene/tree_a{[64,128,192].index(s)+1}.png").convert("RGBA")
    same = r.tobytes()==a.tobytes()
    print(f"tree.png NEAREST->{s}: identical_to_tree_a{ [64,128,192].index(s)+1 } = {same}")
