import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
im=Image.open("assets/npc/w2_a1_1926.png").convert("RGBA"); px=im.load()
# 头区 y0..13，打印 0..16 列的字符图（每色一个字母）
cols={}
for y in range(0,14):
    row=""
    for x in range(0,18):
        p=px[x,y]
        if p[3]==0: row+="."
        else:
            k=p[:3]
            if k not in cols: cols[k]="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghij"[len(cols)]
            row+=cols[k]
    print("%2d %s"%(y,row))
print()
for k,v in cols.items(): print(v,"#%02x%02x%02x"%k)
