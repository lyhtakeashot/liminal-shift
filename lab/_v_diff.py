import sys,hashlib
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
def h(p): return hashlib.md5(open(p,"rb").read()).hexdigest()[:10]
for f in ["a1_1926","a2_1951","a3_1976"]:
    print("w1",f,h(f"assets/npc/w1_{f}.png"))
for i in ["w1","w2","m1","m2","w3","m3"]:
    pass
import glob,os
# 同名 id 跨帧两两比像素差
from itertools import combinations
groups={}
for p in glob.glob("assets/npc/*_a*.png"):
    nid=os.path.basename(p).split("_")[0]
    groups.setdefault(nid,[]).append(p)
for nid,ps in sorted(groups.items()):
    if len(ps)<2: continue
    ims=[Image.open(p).convert("RGBA") for p in ps]
    for (i,a),(j,b) in combinations(enumerate(ims),2):
        diff=sum(1 for x,y in zip(a.getdata(),b.getdata()) if x!=y)
        print(f"{nid}: {os.path.basename(ps[i])} vs {os.path.basename(ps[j])} -> diffpx={diff}")
