import sys, importlib.util
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
spec=importlib.util.spec_from_file_location("era", r"lab/_npc_era.py")
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
for cid in ("w2","w1","m1"):
    im=m.build(cid,"a1_1926")
    head=im.crop((0,0,32,22)).resize((32*14,22*14),Image.NEAREST)
    head.save("lab/_shots/_head_%s.png"%cid)
    print(cid,"saved")
# palette of w2 head
im=m.build("w2","a1_1926")
from collections import Counter
c=Counter(im.crop((0,0,32,20)).getdata())
for col,n in c.most_common(14): print(n,col)
