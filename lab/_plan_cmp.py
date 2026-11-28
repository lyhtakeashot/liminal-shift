import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image, ImageChops
a=Image.open("lab/_shots/plan_a5_2026.png").convert("RGB")
b=Image.open(r"C:\Users\lyh\.dsh\attachments\v1\objects\48\48afc22a6f83f44008cb89258a70faed93578450050e4be0eabea15014523228").convert("RGB")
print("now",a.size,"user",b.size)
if a.size==b.size:
    d=ImageChops.difference(a,b)
    print("差异包围盒:",d.getbbox())
    px=sum(1 for p in d.getdata() if p!=(0,0,0))
    print("不同像素:",px,"占比 %.4f%%"%(100.0*px/(a.size[0]*a.size[1])))
