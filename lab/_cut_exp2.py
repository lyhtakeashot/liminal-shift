import sys, importlib.util
sys.stdout.reconfigure(encoding="utf-8")
sys.argv=["x"]
from PIL import Image, ImageDraw
spec=importlib.util.spec_from_file_location("era", r"lab/_npc_era.py")
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
cases=["m1","m2","m3"]
fid={"m1":"a2_1951","m2":"a2_1951","m3":"a5_2026"}
cuts=[11,10,9,8]
Z=12
out=Image.new("RGB",(32*Z*len(cuts), 34*Z*len(cases)),(245,243,236))
d=ImageDraw.Draw(out)
for ri,cid in enumerate(cases):
    base=dict(m.LOOKS[(cid,fid[cid])])
    for ci,cy in enumerate(cuts):
        dd=dict(base); dd["cut_y"]=cy; dd["ear"]=False
        m.LOOKS[(cid,fid[cid])]=dd
        try:
            t=m.build(cid,fid[cid])
        except Exception as e:
            print("ERR",cid,cy,e); m.LOOKS[(cid,fid[cid])]=base; continue
        head=t.crop((0,0,32,34)).resize((32*Z,34*Z),Image.NEAREST)
        out.paste(head,(ci*32*Z, ri*34*Z),head)
        d.text((ci*32*Z+3, ri*34*Z+3), f"{cid} {cy}", fill=(200,0,0))
    m.LOOKS[(cid,fid[cid])]=base
out.save("lab/_shots/_cut2.png"); print(out.size)
