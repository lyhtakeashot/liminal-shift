import sys
sys.path.insert(0,"lab")
from PIL import Image
NAMES={"base":"#3a352c","water":"#38506b","road":"#6d6350","field":"#5d5b3b","mount":"#4a453c",
       "house":"#241f1a","edge":"#0f0d0b","land":"#c9a45c","dam":"#4f4438","tun":"#0b0a08",
       "island":"#6b7a4a","label":"#cfc4a8","ink":"#1a1814"}
SYM={"#3a352c":".","#38506b":"~","#6d6350":"=","#5d5b3b":",","#4a453c":"^","#241f1a":"#",
     "#0f0d0b":"#","#c9a45c":"*","#4f4438":"D","#0b0a08":"X","#6b7a4a":"i","#cfc4a8":"+","#1a1814":":"}
for name in ["minimap_a1_1926.png","minimap_a5_2026.png","mapbig_a1_1926.png"]:
    im=Image.open("assets/ui/"+name).convert("RGB")
    w,h=im.size; cols,rows=40,20
    print("==",name,im.size,"colors:",len(set(im.getdata())))
    for r in range(rows):
        line=""
        for c in range(cols):
            box=(c*w//cols,r*h//rows,(c+1)*w//cols,(r+1)*h//rows)
            cnt={}
            for px in im.crop(box).getdata(): cnt[px]=cnt.get(px,0)+1
            top=max(cnt.items(),key=lambda kv:kv[1])[0]
            hexs="#%02x%02x%02x"%top
            line+=SYM.get(hexs,"?")
        print("   ",line)
