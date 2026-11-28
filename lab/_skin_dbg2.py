import sys, importlib.util
sys.stdout.reconfigure(encoding="utf-8")
sys.argv=["x"]
spec=importlib.util.spec_from_file_location("era", r"lab/_npc_era.py")
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
def skinish(r,g,b):
    return b < r-12 and r > 90 and g > b and (r-b) > 22
for cid,fid in [("w1","a2_1951"),("w2","a2_1951"),("m1","a2_1951"),("m2","a2_1951"),("m1","a4_2001"),("m2","a4_2001"),("m3","a5_2026")]:
    t=m.build(cid,fid); p=t.load()
    px=[p[x,y][:3] for y in range(0,26) for x in range(32) if p[x,y][3] and skinish(*p[x,y][:3])]
    if px:
        n=len(px)
        avg=tuple(sum(c[i] for c in px)//n for i in range(3))
        print(f"{cid} {fid} skinpx={n} avg=#{avg[0]:02x}{avg[1]:02x}{avg[2]:02x}")
    else:
        print(f"{cid} {fid} skinpx=0")
