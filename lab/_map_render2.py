import json,sys,os
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image, ImageDraw, ImageFont
d=json.load(open("data/frames.json",encoding="utf-8"))
npc=json.load(open("data/npc.json",encoding="utf-8"))["npcs"]
W,H=d["world"]["width"],d["world"]["height"]
SC=0.30; PAD=58
iw,ih=int(W*SC),int(H*SC)
F=r"C:\Windows\Fonts\NotoSansSC-VF.ttf"
font=ImageFont.truetype(F,13); small=ImageFont.truetype(F,11); big=ImageFont.truetype(F,19); tiny=ImageFont.truetype(F,10)
os.makedirs("lab/_shots",exist_ok=True)
def col(c,default=(120,120,120)):
    if not c: return default
    c=c.lstrip("#"); return tuple(int(c[i:i+2],16) for i in (0,2,4))

for f in d["frames"]:
    img=Image.new("RGB",(iw+PAD*2,ih+PAD*2+40),(26,28,26))
    dr=ImageDraw.Draw(img)
    def T(p): return (PAD+int(p[0]*SC), PAD+int(p[1]*SC))
    dr.rectangle([PAD,PAD,PAD+iw,PAD+ih],fill=col(f.get("ground"),(110,122,76)))
    # 1) 宅基地（无 label 的 solid=False 大块）
    for s in f["shapes"]:
        if s["type"]=="rect" and not s.get("label") and not s.get("road"):
            x,y,w,h=s["rect"]
            if w*h>=20000:
                a=T((x,y)); b=T((x+w,y+h))
                dr.rectangle([a,b],fill=(146,132,96),outline=(70,62,44))
                dr.text((a[0]+4,a[1]+3),f"宅基地 {x//32},{y//32}",fill=(58,50,34),font=tiny)
    # 2) 路面
    for s in f["shapes"]:
        if s["type"]=="rect" and s.get("road"):
            x,y,w,h=s["rect"]; dr.rectangle([T((x,y)),T((x+w,y+h))],fill=(154,150,142))
        elif s["type"]=="polygon" and "路" in (s.get("label") or ""):
            pts=[T(p) for p in s["points"]]
            if len(pts)>=3: dr.polygon(pts,fill=(154,150,142))
    # 3) 无 label 的实心块（建筑）
    for s in f["shapes"]:
        if s["type"]=="rect" and not s.get("label") and not s.get("road") and s.get("solid"):
            x,y,w,h=s["rect"]; dr.rectangle([T((x,y)),T((x+w,y+h))],fill=(96,74,58),outline=(30,24,18))
    # 4) 有 label 的地物
    for s in f["shapes"]:
        lab=s.get("label") or ""
        if s["type"]=="polygon" and lab and "路" not in lab:
            pts=[T(p) for p in s["points"]]
            if len(pts)>=3: dr.polygon(pts,fill=col(s.get("color"),(90,120,140)))
        elif s["type"]=="rect" and lab:
            x,y,w,h=s["rect"]; dr.rectangle([T((x,y)),T((x+w,y+h))],fill=col(s.get("color"),(120,100,70)),outline=(24,20,16))
        elif s["type"]=="circle":
            cx,cy=s["center"]; rr=s["radius"]
            a=T((cx-rr,cy-rr)); b=T((cx+rr,cy+rr))
            dr.ellipse([a,b],fill=col(s.get("color"),(120,120,120)),outline=(24,20,16))
    # 网格
    for gx in range(0,W//32+1,10):
        x=PAD+int(gx*32*SC); dr.line([(x,PAD),(x,PAD+ih)],fill=(72,76,72))
        if gx%20==0: dr.text((x-8,PAD+ih+6),str(gx),fill=(160,160,150),font=small)
    for gy in range(0,H//32+1,10):
        y=PAD+int(gy*32*SC); dr.line([(PAD,y),(PAD+iw,y)],fill=(72,76,72))
        if gy%20==0: dr.text((PAD-30,y-6),str(gy),fill=(160,160,150),font=small)
    # 热点 / 旁听 / NPC / 起点
    for h in f["hotspots"]:
        x,y=T(h["pos"]); dr.ellipse([x-4,y-4,x+4,y+4],outline=(255,214,102),width=2)
        dr.text((x+6,y+2),h["title"],fill=(255,214,102),font=small)
    for z in f.get("hearsay",[]):
        x,y=T(z["at"]); rr=z["radius"]*SC
        dr.ellipse([x-rr,y-rr,x+rr,y+rr],outline=(120,200,255),width=1)
        dr.text((x-rr,y-rr-13),z["scene"],fill=(120,200,255),font=tiny)
    seen=set()
    for n in npc:
        if n["frame"]!=f["id"]: continue
        x,y=T(n["pos"]); dr.rectangle([x-5,y-10,x+5,y],fill=(240,120,140),outline=(20,20,20))
        if n["id"] not in seen: dr.text((x+7,y-10),n["id"],fill=(255,180,190),font=small); seen.add(n["id"])
    if f["id"]==d["start_frame"]:
        x,y=T(d["start_pos"])
        dr.line([x-9,y,x+9,y],fill=(255,255,255),width=2); dr.line([x,y-9,x,y+9],fill=(255,255,255),width=2)
        dr.text((x+11,y+4),"start",fill=(255,255,255),font=small)
    # 标题 + 图例
    dr.text((PAD,18),f"{f['id']}  {f['year']}   形状{len(f['shapes'])} 热点{len(f['hotspots'])}",fill=(240,236,220),font=big)
    lx=PAD+iw-430; ly=14
    leg=[((146,132,96),"宅基地/院"),((154,150,142),"路"),((63,95,110),"河"),((96,74,58),"建筑(实心)"),((124,180,120),"树/田") ]
    for i,(c1,t) in enumerate(leg):
        dr.rectangle([lx+i*86,ly+4,lx+i*86+12,ly+16],fill=c1,outline=(200,200,200)); dr.text((lx+i*86+15,ly+3),t,fill=(210,206,196),font=tiny)
    dr.text((PAD,ih+PAD+24),"坐标单位：格（1 格 = 32px）｜下轴 = gx 列，左轴 = gy 行",fill=(150,150,150),font=small)
    p=f"lab/_shots/map_{f['id']}.png"; img.save(p); print(p)
