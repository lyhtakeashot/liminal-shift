import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
import numpy as np
src=Image.open(r"美术资产/主角/Sprite-主角-Sheet.png").convert("RGBA")
f=src.crop((0,0,32,32))
a=np.asarray(f)
cols={}
for y in range(32):
    for x in range(32):
        t=tuple(a[y,x])
        if t[3]<32: continue
        cols.setdefault(t[:3],0)
        cols[t[:3]]+=1
top=sorted(cols.items(),key=lambda kv:-kv[1])
print("colors:",len(top))
syms="123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
mp={}
for i,(c,n) in enumerate(top[:30]):
    mp[c]=syms[i] if i<len(syms) else "?"
for i,(c,n) in enumerate(top[:30]):
    print(f"  {mp[c]} rgb{c} {n}")
print()
for y in range(32):
    row=""
    for x in range(32):
        t=tuple(a[y,x])
        if t[3]<32: row+="."
        else: row+=mp.get(t[:3],"#")
    print(f"{y:2d} {row}")
