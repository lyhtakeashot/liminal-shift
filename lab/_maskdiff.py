import sys,json
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
S,SC,OX,OY=32,0.42,96,86
def mask_of(path):
    im=Image.open(path).convert("RGB"); W,H=150,112; m=[[False]*W for _ in range(H)]
    for gy in range(H):
        for gx in range(W):
            x=int(OX+(gx+0.5)*S*SC); y=int(OY+(gy+0.5)*S*SC)
            r,g,b=im.getpixel((x,y))
            m[gy][gx]=abs(r-196)<26 and abs(g-72)<26 and abs(b-140)<26
    return m
old=mask_of(r"C:\Users\lyh\.dsh\attachments\v1\objects\48\48afc22a6f83f44008cb89258a70faed93578450050e4be0eabea15014523228")
new=mask_of("lab/_shots/plan_a5_2026.png")
diff=[(x,y) for y in range(112) for x in range(150) if old[y][x]!=new[y][x]]
print("格级差异:",len(diff))
from collections import Counter
print("按列分布:",Counter(x//10*10 for x,y in diff).most_common())
print("样例:",sorted(diff)[:15], "...", sorted(diff)[-8:])
