import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image, ImageDraw
items=[("w1","a1_1926"),("w1","a2_1951"),("w1","a3_1976"),
       ("w2","a1_1926"),("w2","a2_1951"),("w2","a3_1976"),
       ("m1","a2_1951"),("m1","a4_2001"),("m2","a2_1951"),
       ("m2","a4_2001"),("w3","a5_2026"),("m3","a5_2026")]
S=6; cw,ch=32*S,64*S; gap=10; cols=6
rows=(len(items)+cols-1)//cols
W=gap+cols*(cw+gap); H=gap+rows*(ch+18+gap)
out=Image.new("RGB",(W,H),(46,44,40)); d=ImageDraw.Draw(out)
for i,(nid,f) in enumerate(items):
    r,c=divmod(i,cols)
    x=gap+c*(cw+gap); y=gap+r*(ch+18+gap)
    im=Image.open(f"assets/npc/{nid}_{f}.png").convert("RGBA").resize((cw,ch),Image.NEAREST)
    out.paste(im,(x,y),im)
    d.text((x+2,y+ch+2),nid+" "+f,fill=(235,225,205))
out.save("lab/_shots/_era12.png")
print(out.size)
