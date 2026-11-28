import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
sheet=Image.open("美术资产/主角/Sprite-主角-Sheet.png").convert("RGBA")
f=sheet.crop((9*32,0,10*32,32))
px=f.load()
T=(213,200,170)
pts=[(x,y) for y in range(32) for x in range(32) if px[x,y][3]>0 and px[x,y][:3]==T]
print("frame9 (213,200,170) count=",len(pts))
print("  pts=",pts)
xs=[p[0] for p in pts]; ys=[p[1] for p in pts]
print("  bbox=",(min(xs),min(ys),max(xs),max(ys)) if pts else None)
# 相邻一圈其它颜色
if pts:
    import collections
    c=collections.Counter()
    for x,y in pts:
        for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
            nx,ny=x+dx,y+dy
            if 0<=nx<32 and 0<=ny<32 and px[nx,ny][3]>0: c[px[nx,ny][:3]]+=1
    print("  neighbors:",c.most_common(6))
