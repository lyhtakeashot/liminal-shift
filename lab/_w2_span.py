import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
im=Image.open("assets/npc/w2_a1_1926.png").convert("RGBA")
p=im.load(); W,H=im.size
for y in range(0,26):
    xs=[x for x in range(W) if p[x,y][3]>0]
    if not xs: print("%2d empty"%y); continue
    runs=[];s=xs[0];prev=xs[0]
    for x in xs[1:]:
        if x!=prev+1: runs.append((s,prev)); s=x
        prev=x
    runs.append((s,prev))
    print("%2d %-30s %s"%(y,runs,"".join("#" if p[x,y][3]>0 else "." for x in range(W))))
