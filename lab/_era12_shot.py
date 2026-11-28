import sys, os
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image, ImageDraw
ORDER=[("w1","a1_1926"),("w2","a1_1926"),("w1","a2_1951"),("w2","a2_1951"),("m1","a2_1951"),("m2","a2_1951"),
       ("w1","a3_1976"),("w2","a3_1976"),("m1","a4_2001"),("m2","a4_2001"),("w3","a5_2026"),("m3","a5_2026")]
Z=6; PAD=8; LBL=12
cols=6; rows=2
cw, ch = 32*Z+PAD*2, 64*Z+PAD*2+LBL
out=Image.new("RGB",(cw*cols, ch*rows),(250,248,242))
d=ImageDraw.Draw(out)
for i,(cid,fid) in enumerate(ORDER):
    im=Image.open("assets/npc/%s_%s.png"%(cid,fid)).convert("RGBA")
    big=im.resize((32*(Z//2)*2//2*2//2 if False else 32*Z,64*Z),Image.NEAREST) if False else im.resize((32*Z,64*Z),Image.NEAREST)
    cx=(i%cols)*cw+PAD; cy=(i//cols)*ch+PAD
    # 棋盘底，看透明区
    for by in range(0,64*Z,8):
        for bx in range(0,32*Z,8):
            if (bx//8+by//8)%2==0:
                d.rectangle([cx+bx,cy+by,cx+bx+7,cy+by+7],fill=(226,222,212))
    out.paste(big,(cx,cy),big)
    d.text((cx,cy+64*Z+2),"%s %s"%(cid,fid[:7]),fill=(30,30,30))
out.save("lab/_shots/_era12b.png")
print("ok", out.size)
