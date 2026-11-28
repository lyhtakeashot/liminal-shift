import sys, importlib.util
sys.stdout.reconfigure(encoding="utf-8")
spec=importlib.util.spec_from_file_location("era", r"lab/_npc_era.py")
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
def greys(im):
    p=im.load(); out={}
    for y in range(0,26):
        for x in range(0,22):
            c=p[x,y]
            if c[3]==0: continue
            r,g,b=c[:3]
            if max(r,g,b)-min(r,g,b)<=14 and 60<=r<=230:
                out[(x,y)]=(r,g,b)
    return out
im=m.build("w2","a1_1926")
g=greys(im); print("greys",len(g))
xs=[k[0] for k in g]; ys=[k[1] for k in g]
if g: print("bbox x",min(xs),max(xs),"y",min(ys),max(ys)); 
for k in sorted(g)[:12]: print(k,g[k])
# 回到 32x32 内部：先看源帧第9帧同区域
src=m.load()
p=src.load()
print("--- source frame9 colors x0..22 y0..14 ---")
from collections import Counter
c=Counter()
for y in range(0,14):
    for x in range(0,23):
        if p[x,y][3]>0: c[p[x,y][:3]]+=1
for col,n in c.most_common(10): print(n,col)
