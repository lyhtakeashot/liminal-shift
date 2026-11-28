import json,sys,os
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image, ImageDraw, ImageFont
d=json.load(open("data/frames.json",encoding="utf-8"))
npc=json.load(open("data/npc.json",encoding="utf-8"))["npcs"]
W,H=d["world"]["width"],d["world"]["height"]
SC=0.30; PAD=56
iw,ih=int(W*SC),int(H*SC)
FONT=r"C:\Windows\Fonts\NotoSansSC-VF.ttf"
font=ImageFont.truetype(FONT,13); small=ImageFont.truetype(FONT,11); big=ImageFont.truetype(FONT,18)
os.makedirs("lab/_shots",exist_ok=True)

def col(c,default=(120,120,120)):
    if not c: return default
    c=c.lstrip("#")
    return tuple(int(c[i:i+2],16) for i in (0,2,4))

for f in d["frames"]:
    img=Image.new("RGB",(iw+PAD*2,ih+PAD*2+34),(28,30,28))
    dr=ImageDraw.Draw(img)
    dr.rectangle([PAD,PAD,PAD+iw,PAD+ih],fill=col(f.get("ground"),(110,122,76)))
    def T(p): return (PAD+int(p[0]*SC), PAD+int(p[1]*SC))
    # 形状
    for s in f["shapes"]:
        lab=s.get("label","")
        if s["type"]=="polygon":
            pts=[T(p) for p in s["points"]]
            if len(pts)<3: continue
            fill=col(s.get("color"),(140,140,140))
            dr.polygon(pts,fill=fill,outline=(20,20,20) if s.get("solid") else None)
        elif s["type"]=="rect":
            x,y,w,h=s["rect"]; a=T((x,y)); b=T((x+w,y+h))
            if s.get("road"):
                fill=(150,146,138)
            else:
                fill=col(s.get("color"),(150,150,150))
            dr.rectangle([a,b],fill=fill)
        elif s["type"]=="circle":
            cx,cy=s["center"]; r=s["radius"]*SC
            a=T((cx-r/SC,cy-r/SC)); b=T((cx+r/SC,cy+r/SC))
            dr.ellipse([a,b],fill=col(s.get("color"),(150,150,150)))
    # 网格
    for gx in range(0,W//32+1,10):
        x=PAD+int(gx*32*SC); dr.line([(x,PAD),(x,PAD+ih)],fill=(0,0,0,40) if False else (60,64,60))
        if gx%20==0: dr.text((x-8,PAD+ih+6),str(gx),fill=(150,150,150),font=small)
    for gy in range(0,H//32+1,10):
        y=PAD+int(gy*32*SC); dr.line([(PAD,y),(PAD+iw,y)],fill=(60,64,60))
        if gy%20==0: dr.text((PAD-30,y-6),str(gy),fill=(150,150,150),font=small)
    # 热点
    for h in f["hotspots"]:
        x,y=T(h["pos"])
        dr.ellipse([x-4,y-4,x+4,y+4],outline=(255,214,102),width=2)
        dr.text((x+6,y+2),h["title"],fill=(255,214,102),font=small)
    # 旁听
    for z in f.get("hearsay",[]):
        x,y=T(z["at"]); r=z["radius"]*SC
        dr.ellipse([x-r,y-r,x+r,y+r],outline=(120,200,255),width=1)
        dr.text((x-r,y-r-13),z["scene"],fill=(120,200,255),font=small)
    # NPC
    seen=set()
    for n in npc:
        if n["frame"]!=f["id"]: continue
        x,y=T(n["pos"])
        dr.rectangle([x-5,y-10,x+5,y],fill=(240,120,140),outline=(20,20,20))
        if n["id"] not in seen:
            dr.text((x+7,y-10),n["id"],fill=(255,180,190),font=small); seen.add(n["id"])
    # 起点
    if f["id"]==d["start_frame"]:
        x,y=T(d["start_pos"]); dr.line([x-8,y,x+8,y],fill=(255,255,255),width=2); dr.line([x,y-8,x,y+8],fill=(255,255,255),width=2)
        dr.text((x+10,y+4),"start",fill=(255,255,255),font=small)
    dr.text((PAD,20),f"{f['id']}   {f['year']}   形状 {len(f['shapes'])}   热点 {len(f['hotspots'])}",fill=(240,236,220),font=big)
    dr.text((PAD,ih+PAD+22),"坐标单位：格（1 格 = 32px，左轴=gy 行，下轴=gx 列）",fill=(150,150,150),font=small)
    p=f"lab/_shots/map_{f['id']}.png"
    img.save(p); print(p,img.size)
