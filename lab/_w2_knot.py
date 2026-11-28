import sys, importlib.util
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image, ImageDraw
spec=importlib.util.spec_from_file_location("era", r"lab/_npc_era.py")
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
A=[(30,25,22),(58,47,38),(92,74,56),(126,102,78)]
m.LOOKS[("w2","a1_1926")]["hair"]=m.ramp(*A)
base=m.build("w2","a1_1926")
rp=m.ramp(*A)
print("rp",rp)

def knot(im, cx, cy, r, rp):
    im=im.copy(); p=im.load(); W,H=im.size
    for y in range(cy-r, cy+r+1):
        for x in range(cx-r, cx+r+1):
            if not (0<=x<W and 0<=y<H): continue
            d=((x-cx)**2+(y-cy)**2)**0.5
            if d>r+0.4: continue
            if d>r-0.8: p[x,y]=rp[0]+(255,)
            else: p[x,y]=(rp[2] if y<cy else rp[1])+(255,)
    # 暗边：与透明相邻的结边缘再压一档
    return im

v1=base
v2=knot(base,3,11,3,rp)
v3=knot(base,3,12,4,rp)
out=[("A",v1),("A+knot3",v2),("A+knot4",v3)]
W=32*10;H=64*10
c=Image.new("RGB",(len(out)*W,H+26),(58,74,58))
d=ImageDraw.Draw(c)
for i,(k,im) in enumerate(out):
    t=im.resize((W,H),Image.NEAREST); c.paste(t,(i*W,0),t); d.text((i*W+8,H+4),k,fill=(240,236,220))
c.save("lab/_shots/_w2knot_cmp.png")
v2.crop((0,0,32,24)).resize((32*16,24*16),Image.NEAREST).save("lab/_shots/_w2knot3.png")
print("ok")
