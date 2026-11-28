import sys, importlib.util
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image, ImageDraw
spec=importlib.util.spec_from_file_location("era", r"lab/_npc_era.py")
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

def cut_top(im, n, corner=2):
    """把头顶 n 行切掉，并把新顶边两端各削 corner 档做圆角；返回与画布同高的图（底部锚定不变）。"""
    w,h=im.size
    out=Image.new("RGBA",(w,h),(0,0,0,0))
    out.alpha_composite(im,(0,-n))
    p=out.load()
    # 找新顶边（第一行有像素的行）
    top=None
    for y in range(h):
        if any(p[x,y][3]>0 for x in range(w)):
            top=y; break
    if top is None: return out
    for i in range(corner):
        y=top+i
        xs=[x for x in range(w) if p[x,y][3]>0]
        if not xs: continue
        lim=i+1
        for x in range(xs[0], min(xs[0]+lim, w)): p[x,y]=(0,0,0,0)
        for x in range(max(xs[-1]-lim+1,0), xs[-1]+1): p[x,y]=(0,0,0,0)
    # 重新描边：与透明相邻的最外一圈压暗
    snap=out.copy(); q=snap.load()
    for y in range(h):
        for x in range(w):
            if q[x,y][3]==0: continue
            nb=[(x-1,y),(x+1,y),(x,y-1),(x,y+1)]
            edge=any(0<=a<w and 0<=b<h and q[a,b][3]==0 for a,b in nb)
            if edge:
                r,g,b,a=q[x,y]
                p[x,y]=(int(r*0.62),int(g*0.62),int(b*0.62),a)
    return out

base=m.build("w2","a1_1926")
outs=[("0",base),("3",cut_top(base,3)),("4",cut_top(base,4)),("5",cut_top(base,5))]
Z=6
c=Image.new("RGB",(len(outs)*(32*Z+12),64*Z+26),(58,74,58)); d=ImageDraw.Draw(c)
for i,(k,im) in enumerate(outs):
    t=im.resize((32*Z,64*Z),Image.NEAREST); c.paste(t,(i*(32*Z+12)+6,0),t)
    d.text((i*(32*Z+12)+8,64*Z+4),"cut"+k,fill=(240,236,220))
c.save("lab/_shots/_w2_cuttop.png"); print("ok")
