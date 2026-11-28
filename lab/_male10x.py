import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image, ImageDraw
ORDER=[("w1","a2_1951"),("m1","a2_1951"),("m2","a2_1951"),("m1","a4_2001"),("m2","a4_2001"),("m3","a5_2026")]
Z=10; PAD=10; LBL=14
cw,ch=32*Z+PAD*2,64*Z+PAD*2+LBL
out=Image.new("RGB",(cw*len(ORDER),ch),(245,243,236)); d=ImageDraw.Draw(out)
for i,(cid,fid) in enumerate(ORDER):
    im=Image.open("assets/npc/%s_%s.png"%(cid,fid)).convert("RGBA").resize((32*Z,64*Z),Image.NEAREST)
    cx=i*cw+PAD; cy=PAD
    for by in range(0,64*Z,10):
        for bx in range(0,32*Z,10):
            if (bx//10+by//10)%2==0: d.rectangle([cx+bx,cy+by,cx+bx+9,cy+by+9],fill=(220,216,206))
    out.paste(im,(cx,cy),im)
    d.text((cx,cy+64*Z+2),"%s %s"%(cid,fid[:7]),fill=(20,20,20))
out.save("lab/_shots/_male10x.png"); print(out.size)
