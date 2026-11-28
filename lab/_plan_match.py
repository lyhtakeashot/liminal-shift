import sys, json, subprocess, io
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image, ImageDraw, ImageFont, ImageChops
S=32; SC=0.42; OX,OY=96,86
def font(sz):
    for p in ("assets/fonts/NotoSansSC-VF.ttf","C:/Windows/Fonts/msyh.ttc"):
        try: return ImageFont.truetype(p,sz)
        except Exception: pass
    return ImageFont.load_default()
FT,FS=font(30),font(17)
USER=Image.open(r"C:\Users\lyh\.dsh\attachments\v1\objects\48\48afc22a6f83f44008cb89258a70faed93578450050e4be0eabea15014523228").convert("RGB")
def bb(s):
    p=s.get("points") or []
    if len(p)>=2 and isinstance(p[0],list):
        xs=[q[0] for q in p]; ys=[q[1] for q in p]
        return min(xs)/S,min(ys)/S,max(xs)/S,max(ys)/S
    r=s.get("rect") or [0,0,0,0]
    return r[0]/S,r[1]/S,(r[0]+r[2])/S,(r[1]+r[3])/S
def render(f):
    W,H=4800,3600; cw,ch=int(W*SC),int(H*SC)
    im=Image.new("RGB",(cw+OX+50,ch+OY+50),(24,24,26)); dr=ImageDraw.Draw(im)
    def px(x,y): return OX+x*SC, OY+y*SC
    def box(a,b,c,e):
        p=px(a*S,b*S); q=px(c*S,e*S); return (p[0],p[1],q[0],q[1])
    dr.rectangle(box(0,0,W/S,H/S),fill=(96,108,78))
    def ds(s,fill_poly,fill_box):
        pts=s.get("points") or []
        if len(pts)>=3: dr.polygon([px(q[0],q[1]) for q in pts],fill=fill_poly)
        else:
            a,b,c,e=bb(s); dr.rectangle(box(a,b,c,e),fill=fill_box)
    for s in f["shapes"]:
        L=s.get("label","")
        if L in ("崖","坡肩","围栏","空房"): continue
        if L=="河": ds(s,(78,110,140),(78,110,140)); continue
        if L=="路": ds(s,(150,144,128),(150,144,128)); continue
        if s.get("type")=="house":
            a,b,c,e=bb(s); dr.rectangle(box(a,b,c,e),fill=(132,104,66),outline=(60,44,26)); continue
        ds(s,(150,132,96),(112,90,60) if s.get("solid") else (170,156,120))
    for L,col in (("崖",(196,72,140)),("空房",(226,132,52)),("围栏",(120,220,120)),("坡肩",(255,220,70))):
        for s in f["shapes"]:
            if s.get("label")==L: ds(s,col,col)
    for h in f.get("hotspots",[]):
        x,y=h["pos"]; cx,cy=px(x,y); dr.ellipse((cx-4,cy-4,cx+4,cy+4),outline=(255,230,90),width=2)
    dr.text((OX,16),"%s  %d   粉=山体(按真实多边形)  棕框=房屋  蓝=河  灰=路  黄圈=热点"%(f["id"],f["year"]),font=FT,fill=(240,240,240))
    for gx in range(0,151,10):
        a=px(gx*S,0); dr.text((a[0]-9,OY-24),str(gx),font=FS,fill=(220,220,220)); dr.line([(a[0],OY),(a[0],OY+H*SC)],fill=(255,255,255),width=1)
    for gy in range(0,113,10):
        a=px(0,gy*S); dr.text((OX-38,a[1]-8),str(gy),font=FS,fill=(220,220,220)); dr.line([(OX,a[1]),(OX+W*SC,a[1])],fill=(255,255,255),width=1)
    return im
revs=subprocess.run(["git","log","--format=%h","-14"],capture_output=True,text=True).stdout.split()
best=[]
for r in revs:
    try:
        raw=subprocess.run(["git","show",r+":data/frames.json"],capture_output=True,text=True,encoding="utf-8").stdout
        d=json.loads(raw)
    except Exception as e:
        continue
    f=[x for x in d["frames"] if x["id"]=="a5_2026"][0]
    im=render(f)
    if im.size!=USER.size: continue
    diff=ImageChops.difference(im,USER)
    px=sum(1 for p in diff.get_flattened_data() if p!=(0,0,0)) if hasattr(diff,"get_flattened_data") else sum(1 for p in diff.getdata() if p!=(0,0,0))
    best.append((px,r))
best.sort()
for px,r in best[:6]: print("%7d px  %s"%(px,r))
