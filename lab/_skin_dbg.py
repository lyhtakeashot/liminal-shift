import sys, importlib.util
from collections import Counter
sys.stdout.reconfigure(encoding="utf-8")
sys.argv=["x"]
spec=importlib.util.spec_from_file_location("era", r"lab/_npc_era.py")
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
for cid,fid in [("w1","a2_1951"),("m1","a2_1951"),("m2","a2_1951"),("m1","a4_2001")]:
    t=m.build(cid,fid)
    p=t.load()
    c=Counter()
    for y in range(0,22):
        for x in range(32):
            if p[x,y][3]:
                c[p[x,y][:3]]+=1
    print(cid,fid,"head-top6",[ (f"#{r:02x}{g:02x}{b:02x}",n) for (r,g,b),n in c.most_common(6)])
