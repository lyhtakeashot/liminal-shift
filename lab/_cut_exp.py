import sys, importlib.util
sys.stdout.reconfigure(encoding="utf-8")
sys.argv=["x"]
from PIL import Image, ImageDraw
spec=importlib.util.spec_from_file_location("era", r"lab/_npc_era.py")
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
rows=[]
cases=[("m1","a2_1951"),("m2","a2_1951"),("m3","a5_2026")]
cuts=[13,12,11,10]
Z=8
cw,ch=32*Z+8,64*Z+8
out=Image.new("RGB",(cw*len(cuts), ch*len(cases)),(245,243,236))
d=ImageDraw.Draw(out)
for ri,(cid,fid) in enumerate(cases):
    base=dict(m.LOOKS[(cid,fid)])
    for ci,cy in enumerate(cuts):
        m.LOOKS[(cid,fid)]=dict(base); m.LOOKS[(cid,fid)]["cut_y"]=cy
        t=m.build(cid,fid)
        big=t.resize((32*Z,64*Z),Image.NEAREST)
        out.paste(big,(ci*cw+4, ri*ch+4),big)
        d.text((ci*cw+4, ri*ch+64*Z+6-8), f"{cid} cut={cy}", fill=(20,20,20))
    m.LOOKS[(cid,fid)]=base
out.save("lab/_shots/_cut_variants.png")
print(out.size)
