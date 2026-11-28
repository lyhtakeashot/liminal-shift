import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image

def cut(img):
    im=img.convert("RGBA"); px=im.load(); w,h=im.size
    c=[px[0,0],px[w-1,0],px[0,h-1],px[w-1,h-1]]
    br=sum(p[0] for p in c)/4; bg=sum(p[1] for p in c)/4; bb=sum(p[2] for p in c)/4
    for y in range(h):
        for x in range(w):
            r,g,b,a=px[x,y]
            if abs(r-br)<22 and abs(g-bg)<22 and abs(b-bb)<22: px[x,y]=(0,0,0,0)
    return im

def outline(im,col=(22,20,18)):
    out=im.copy()
    for y in range(32):
        for x in range(32):
            if im.getpixel((x,y))[3]>0: continue
            for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                nx,ny=x+dx,y+dy
                if 0<=nx<32 and 0<=ny<32 and im.getpixel((nx,ny))[3]>0:
                    out.putpixel((x,y),col+(255,)); break
    return out

def poster(im,n=16):
    rgb=im.convert("RGB").quantize(colors=n,method=Image.MEDIANCUT).convert("RGB")
    out=Image.new("RGBA",(32,32),(0,0,0,0))
    for y in range(32):
        for x in range(32):
            if im.getpixel((x,y))[3]>0: out.putpixel((x,y),rgb.getpixel((x,y))+(255,))
    return out

def sheet(cells,name,S=8):
    bg=(104,116,74); w=len(cells)*(32*S+10)+10; h=32*S+20
    pv=Image.new("RGB",(w,h),bg)
    for i,im in enumerate(cells):
        t=Image.new("RGBA",(32*S,32*S),bg+(255,))
        t.alpha_composite(im.resize((32*S,32*S),Image.NEAREST))
        pv.paste(t.convert("RGB"),(10+i*(32*S+10),10))
    pv.save(r"lab\_shots\%s.png"%name); print("->",name)

hero=Image.open(r"美术资产\主角\Sprite-主角-Sheet.png").convert("RGBA").crop((9*32,0,10*32,32))

src=cut(Image.open(r"assets\npc_raw\w1_gridC.png"))
bb=src.getbbox(); body=src.crop(bb); W,H=body.size
print("bbox",bb,"size",body.size)

# A: 整张压到 30 高
a=fit=None
sc=30.0/H
a=body.resize((max(1,int(W*sc)),30),Image.NEAREST)
c1=Image.new("RGBA",(32,32),(0,0,0,0)); c1.alpha_composite(a,((32-a.width)//2,31-a.height))
c1=outline(poster(c1))

# B: 分段（头 0.24 放成 13 高，身体放成 18 高）
sp=int(H*0.24)
hd=body.crop((0,0,W,sp)); rest=body.crop((0,sp,W,H))
hs=13.0/hd.height; hd2=hd.resize((max(1,int(hd.width*hs)),13),Image.NEAREST)
rs=18.0/rest.height; rs2=rest.resize((max(1,int(rest.width*rs)),18),Image.NEAREST)
c2=Image.new("RGBA",(32,32),(0,0,0,0))
c2.alpha_composite(rs2,((32-rs2.width)//2,31-rs2.height))
c2.alpha_composite(hd2,((32-hd2.width)//2,31-rs2.height-hd2.height+1))
c2=outline(poster(c2))

sheet([hero,c1,c2],"_cmpC")
