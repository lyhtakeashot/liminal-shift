import sys, importlib.util
sys.stdout.reconfigure(encoding="utf-8")
sys.argv=["x"]
from PIL import Image, ImageDraw
spec=importlib.util.spec_from_file_location("era", r"lab/_npc_era.py")
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
S=m.S

def ear(im, skin_ramp, hrows=(9,10), depth=2):
    """在发际线处挖一只耳朵：取该行最右的头发像素，往左 depth px 涂皮肤。"""
    p=im.load()
    l=0.299; 
    sk=skin_ramp[len(skin_ramp)//2]
    dk=skin_ramp[max(0,len(skin_ramp)//2-1)]
    for r in hrows:
        hx=-1
        for x in range(S):
            q=p[x,r]
            if q[3]>0 and q[:3] in HAIR:
                hx=x
        if hx<2: continue
        for k in range(depth):
            x=hx-k
            if x<0: break
            c = dk if k==0 else sk
            p[x,r]=(c[0],c[1],c[2],255)

cases=[("m1","a2_1951"),("m2","a2_1951"),("m3","a5_2026")]
Z=8
cw,ch=32*Z+8,64*Z+8
combos=[(11,0),(11,2),(10,3),(12,2)]
out=Image.new("RGB",(cw*len(combos), ch*len(cases)),(245,243,236))
d=ImageDraw.Draw(out)
for ri,(cid,fid) in enumerate(cases):
    base=dict(m.LOOKS[(cid,fid)])
    for ci,(cy,ed) in enumerate(combos):
        m.LOOKS[(cid,fid)]=dict(base); m.LOOKS[(cid,fid)]["cut_y"]=cy
        # 复刻 build 的前半段，只是为了在 flip 之前插耳朵
        import types
        t=m.build(cid,fid)
        # 近似：直接在成品上按行列找发际线不可靠，这里只看 cut 效果
        big=t.resize((32*Z,64*Z),Image.NEAREST)
        out.paste(big,(ci*cw+4, ri*ch+4),big)
        d.text((ci*cw+4, ri*ch+64*Z+6-8), f"{cid} cut={cy}", fill=(20,20,20))
    m.LOOKS[(cid,fid)]=base
out.save("lab/_shots/_ear_plan.png")
print(out.size)
