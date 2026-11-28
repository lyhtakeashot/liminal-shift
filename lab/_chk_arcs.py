import json,sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image,ImageDraw
S=32; W,H=150,112; Z=6
d=json.load(open("data/frames.json",encoding="utf-8"))
fr=[f for f in d["frames"] if f["id"]=="a5_2026"][0]
im=Image.new("RGB",(W*Z,H*Z),(24,26,24)); dr=ImageDraw.Draw(im)
def P(pts): return [(p[0]/S*Z,p[1]/S*Z) for p in pts]
for s in fr["shapes"]:
    t=s.get("type")
    if t=="polygon" and s.get("label")=="崖":
        dr.polygon(P(s["points"]),fill=(96,96,100))
    elif t=="polygon" and s.get("label")=="路":
        dr.polygon(P(s["points"]),fill=(70,70,70))
    elif t=="rect" and s.get("label")=="路":
        x,y,w,h=[v/S*Z for v in s["rect"]]; dr.rectangle([x,y,x+w,y+h],fill=(70,70,70))
    elif t=="house":
        from_x,from_y=s["pos"][0]/S, s["pos"][1]/S
        col=(60,140,90) if "bnd" not in str(s.get("id","")) else (230,180,60)
        dr.rectangle([from_x*Z,from_y*Z,(from_x+19)*Z,(from_y+12)*Z],outline=col,width=2)
dr.text((8,8),"a5_2026  cliffs=grey  road=dark  house=green  BOUNDARY HOUSE=orange",fill=(255,255,255))
im.save("lab/_shots/chk_arcs_a5.png")
print("saved",im.size)
