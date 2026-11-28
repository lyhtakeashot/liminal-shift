import sys, importlib.util
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
spec=importlib.util.spec_from_file_location("era", r"lab/_npc_era.py")
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

variants = {
 "cur": [(26,22,24),(44,38,40)],
 "A":   [(30,25,22),(58,47,38),(92,74,56),(126,102,78)],
 "B":   [(24,20,18),(50,41,34),(84,68,52),(118,96,74),(148,124,96)],
}
out=[]
for k,v in variants.items():
    m.LOOKS[("w2","a1_1926")]["hair"]=m.ramp(*v)
    im=m.build("w2","a1_1926")
    out.append((k,im))
    im.crop((0,0,32,24)).resize((32*14,24*14),Image.NEAREST).save("lab/_shots/_w2hair_%s.png"%k)
    print(k, m.ramp(*v))
# side by side full body
W=32*10;H=64*10
c=Image.new("RGB",(len(out)*W,H+26),(58,74,58))
d=__import__("PIL.ImageDraw",fromlist=["x"]).Draw(c)
for i,(k,im) in enumerate(out):
    t=im.resize((W,H),Image.NEAREST); c.paste(t,(i*W,0),t); d.text((i*W+8,H+4),k,fill=(240,236,220))
c.save("lab/_shots/_w2hair_cmp.png"); print("cmp ok")
