import os,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
d="assets/village/props2"
n=0
for f in sorted(os.listdir(d)):
    if not f.endswith(".png"): continue
    p=os.path.join(d,f)
    im=Image.open(p).convert("RGBA")
    px=im.load()
    w,h=im.size
    for y in range(h):
        for x in range(w):
            r,g,b,a=px[x,y]
            if a==0: continue
            lum=(r*299+g*587+b*114)//1000
            r=int(lum+(r-lum)*0.88); g=int(lum+(g-lum)*0.88); b=int(lum+(b-lum)*0.88)
            r=int(r*0.98); g=int(g*0.98); b=int(b*0.98)
            px[x,y]=(max(0,min(255,r)),max(0,min(255,g)),max(0,min(255,b)),a)
    im.save(p)
    n+=1
print("toned",n)
