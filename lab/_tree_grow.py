import sys, json
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0,"lab")
import _tree_ai as T
from PIL import Image

src = "lab/_tree_src_1.png"
import os
print("src exists", os.path.exists(src))
tgt = {224: "assets/village/scene/tree_a3.png",
       256: "assets/village/scene/tree_a4.png",
       288: "assets/village/scene/tree_a5.png"}
made = {}
for size, path in tgt.items():
    im = T.convert(src, size)
    im.save(path)
    bb = im.getbbox()
    print(f"{path} size={size} bbox={bb} vis={bb[2]-bb[0]}x{bb[3]-bb[1]}")
