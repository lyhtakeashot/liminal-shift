import sys, importlib.util
sys.stdout.reconfigure(encoding="utf-8")
sys.argv=["x"]
spec=importlib.util.spec_from_file_location("era", r"lab/_npc_era.py")
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
print("HAIR set n=", len(m.HAIR), "SKIN n=", len(m.SKIN), "SKIN_HI n=", len(m.SKIN_HI))
im=m.load()
p=im.load()
# 原画逐行统计各语义色
for y in range(0,32):
    row=[]
    for x in range(32):
        t=p[x,y][:3]
        if p[x,y][3]==0: continue
        if t in m.HAIR: c="H"
        elif t in m.SKIN: c="S"
        elif t in m.SKIN_HI: c="W"
        elif t in m.CLOTH: c="C"
        elif t in m.GOLD: c="G"
        else: c="."
        row.append((x,c))
    if row:
        print(y, "".join(c for _,c in row))
