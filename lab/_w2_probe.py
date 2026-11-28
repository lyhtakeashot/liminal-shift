import sys, importlib.util
sys.stdout.reconfigure(encoding="utf-8")
spec=importlib.util.spec_from_file_location("era", r"lab/_npc_era.py")
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
im=m.build("w2","a1_1926"); p=im.load(); W,H=im.size
skin=list(m.SKIN)+list(m.FACE_HI)
print("size",im.size)
# rows: print ascii of first 30 rows
def ch(x,y):
    c=p[x,y]
    if c[3]==0: return "."
    if c[:3] in skin: return "S"
    if c[:3] in m.HAIR: return "H"
    return "#"
for y in range(0,30):
    print("%2d %s"%(y,"".join(ch(x,y) for x in range(W))))
