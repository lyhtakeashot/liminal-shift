import sys, importlib.util
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
spec=importlib.util.spec_from_file_location("era", r"lab/_npc_era.py")
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
im=m.build("w2","a1_1926"); p=im.load(); W,H=im.size
ramp=m.ramp(*m.HAIR_BLACK)
print("hair ramp:",ramp)
# face detect: warm light pixels
def is_face(c):
    r,g,b=c[:3]
    return c[3]>0 and r>150 and g>105 and b<170 and r>b+35
xs=[];ys=[]
for y in range(0,26):
    for x in range(W):
        if is_face(p[x,y]): xs.append(x); ys.append(y)
print("face bbox x",min(xs),max(xs),"y",min(ys),max(ys))
# hair pixels = any pixel in rows<26 not face and dark (lum<80)
hair=[(x,y) for y in range(0,26) for x in range(W) if p[x,y][3]>0 and not is_face(p[x,y]) and sum(p[x,y][:3])/3<90]
print("dark px in head area",len(hair))
for y in range(0,26):
    row="".join("S" if is_face(p[x,y]) else ("h" if (p[x,y][3]>0 and sum(p[x,y][:3])/3<90) else ("#" if p[x,y][3]>0 else ".")) for x in range(W))
    print("%2d %s"%(y,row))
