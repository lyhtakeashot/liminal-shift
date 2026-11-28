import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
im=Image.open(r"美术资产/主角/Sprite-主角-Sheet.png").convert("RGBA")
W,H=im.size; N=W//H
print(f"sheet {W}x{H} frames={N}")
bad=[]
rows=[]
for i in range(N):
    f=im.crop((i*H,0,(i+1)*H,H))
    bb=f.getbbox()
    if bb is None: continue
    x0,y0,x1,y1=bb
    touch=[]
    if x0==0: touch.append("L")
    if x1==32: touch.append("R")
    if y0==0: touch.append("T")
    if y1==32: touch.append("B")
    rows.append((i,bb,",".join(touch)))
    if x0==0 or x1==32:
        bad.append((i,bb,touch))
print("frames touching left/right edge:")
for i,bb,t in bad: print(f"  f{i:2d} bbox={bb} touch={t}")
print("all frames bbox:")
for i,bb,t in rows: print(f"  f{i:2d} {bb} {t}")
