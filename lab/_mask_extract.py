import sys,json
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
S,SC,OX,OY=32,0.42,96,86
im=Image.open(r"C:\Users\lyh\.dsh\attachments\v1\objects\48\48afc22a6f83f44008cb89258a70faed93578450050e4be0eabea15014523228").convert("RGB")
W,H=150,112
def cell(gx,gy):
    x=int(OX+(gx+0.5)*S*SC); y=int(OY+(gy+0.5)*S*SC)
    r,g,b=im.getpixel((x,y))
    return 0<=y<im.size[1] and abs(r-196)<26 and abs(g-72)<26 and abs(b-140)<26
mask=[[cell(x,y) for x in range(W)] for y in range(H)]
print("山体格数:",sum(sum(1 for v in r if v) for r in mask))
# 逐行区间
runs=[]
for y in range(H):
    row=mask[y]; i=0
    while i<W:
        if row[i]:
            j=i
            while j<W and row[j]: j+=1
            runs.append((y,i,j-1)); i=j
        else: i+=1
print("行区间数:",len(runs))
# 垂直合并相同区间
merged=[]
for y,x0,x1 in runs:
    if merged and merged[-1][1]==x0 and merged[-1][2]==x1 and merged[-1][3]==y-1:
        merged[-1][3]=y
    else:
        merged.append([y,x0,x1,y])
print("合并后矩形数:",len(merged))
json.dump([[m[0],m[1],m[2],m[3]] for m in merged],open("lab/_arcmask_rects.json","w"),ensure_ascii=False)
json.dump(mask,open("lab/_arcmask.json","w"))
