import sys, importlib.util
sys.stdout.reconfigure(encoding="utf-8")
sys.argv=["x"]
from PIL import Image
spec=importlib.util.spec_from_file_location("era", r"lab/_npc_era.py")
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
for cid,fid in [("m1","a2_1951"),("m2","a2_1951")]:
    im=m.build(cid,fid); p=im.load()
    d=m.LOOKS[(cid,fid)]
    hair=set(sum((m.ramp(*v) for v in [d["hair"]]),[])) if False else set()
    print("==",cid,fid,"short_hair=",d.get("short_hair"))
    for y in range(0,18):
        row=""
        for x in range(0,24):
            q=p[x,y]
            if q[3]==0: row+="."
            else:
                r,g,b=q[:3]
                mx,mn=max(r,g,b),min(r,g,b)
                if mx-mn<10: row+="k" if mx<90 else ("G" if mx<170 else "W")
                elif r>g>b: row+=("S" if mx>140 else "s")
                else: row+=("B" if b>r else "Y")
        print(f"{y:2d} {row}")
