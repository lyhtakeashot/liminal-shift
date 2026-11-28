import sys, importlib.util
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image, ImageDraw
spec=importlib.util.spec_from_file_location("era", r"lab/_npc_era.py")
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
def greys(im):
    p=im.load(); n=0
    for y in range(0,26):
        for x in range(0,22):
            c=p[x,y]
            if c[3]==0: continue
            r,g,b=c[:3]
            if max(r,g,b)-min(r,g,b)<=14 and 60<=r<=230: n+=1
    return n
im=m.build("w2","a1_1926")
print("greys after threshold change", greys(im))
Z=8
c=Image.new("RGB",(32*Z*2+18,64*Z),(58,74,58))
c.paste(im.resize((32*Z,64*Z),Image.NEAREST),(6,0),im.resize((32*Z,64*Z),Image.NEAREST))
c.save("lab/_shots/_w2_ringfix.png"); print("ok")
