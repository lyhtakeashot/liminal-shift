import sys, json
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image, ImageDraw, ImageFont
S=32; SC=0.42; OX,OY=96,86
def font(sz):
    for p in ("assets/fonts/NotoSansSC-VF.ttf","C:/Windows/Fonts/msyh.ttc","C:/Windows/Fonts/arial.ttf"):
        try: return ImageFont.truetype(p,sz)
        except Exception: pass
    return ImageFont.load_default()
FT,FS,FX=font(30),font(17),font(15)
d=json.load(open("data/frames.json",encoding="utf-8"))
def bb(s):
    p=s.get("points") or []
    if len(p)>=2 and isinstance(p[0],list):
        xs=[q[0] for q in p]; ys=[q[1] for q in p]
        return min(xs)/S,min(ys)/S,max(xs)/S,max(ys)/S
    r=s.get("rect") or [0,0,0,0]
    return r[0]/S,r[1]/S,(r[0]+r[2])/S,(r[1]+r[3])/S
def render(idx):
    f=d["frames"][idx]; W,H=4800,3600
    cw,ch=int(W*SC),int(H*SC)
    im=Image.new("RGB",(cw+OX+50,ch+OY+50),(24,24,26)); dr=ImageDraw.Draw(im)
    def px(x,y): return OX+x*SC, OY+y*SC
    def box(a,b,c,e):
        p=px(a*S,b*S); q=px(c*S,e*S); return (p[0],p[1],q[0],q[1])
    dr.rectangle(box(0,0,W/S,H/S),fill=(96,108,78))
    # 底色：可玩内容（宅基地/田/路/房）
    for s in f["shapes"]:
        L=s.get("label","")
        if L in ("崖","坡肩","围栏","空房"): continue
        if L=="河":
            p=s.get("points") or []
            if len(p)>=3: dr.polygon([px(q[0],q[1]) for q in p],fill=(78,110,140))
            continue
        if L=="路":
            p=s.get("points") or []
            if len(p)>=3: dr.polygon([px(q[0],q[1]) for q in p],fill=(150,144,128))
            else:
                a,b,c,e=bb(s); dr.rectangle(box(a,b,c,e),fill=(150,144,128))
            continue
        p=s.get("points") or []
        if len(p)>=3: dr.polygon([px(q[0],q[1]) for q in p],fill=(150,132,96)); continue
        a,b,c,e=bb(s)
        dr.rectangle(box(a,b,c,e),fill=(112,90,60) if s.get("solid") else (170,156,120))
    # 崖（实心填充）+ 空房
    for L,col,cap in (("崖",(196,72,140),"山体"),("空房",(226,132,52),"边界房"),("围栏",(120,220,120),"围栏")):
        for s in f["shapes"]:
            if s.get("label")!=L: continue
            a,b,c,e=bb(s); dr.rectangle(box(a,b,c,e),fill=col)
    # 标注：按 4 个簇编号
    boxes=[bb(s) for s in f["shapes"] if s.get("label")=="崖"]
    used=[False]*len(boxes); groups=[]
    for i,b in enumerate(boxes):
        if used[i]: continue
        cur=list(b); used[i]=True; ch2=True
        while ch2:
            ch2=False
            for j,c in enumerate(boxes):
                if used[j]: continue
                if not (c[0]>cur[2]+2 or c[2]<cur[0]-2 or c[1]>cur[3]+2 or c[3]<cur[1]-2):
                    cur=[min(cur[0],c[0]),min(cur[1],c[1]),max(cur[2],c[2]),max(cur[3],c[3])]
                    used[j]=True; ch2=True
        groups.append(cur)
    for k,g in enumerate(groups):
        tx,ty=px((g[0]+g[2])/2*S,(g[1]+g[3])/2*S)
        tag="山体%d  gx%d-%d  gy%d-%d"%(k+1,round(g[0]),round(g[2]),round(g[1]),round(g[3]))
        tw=dr.textlength(tag,font=FS)
        dr.rectangle((tx-5,ty-13,tx+tw+5,ty+14),fill=(14,14,16)); dr.text((tx,ty-11),tag,font=FS,fill=(255,150,210))
    hb=[bb(s) for s in f["shapes"] if s.get("label")=="空房"]
    for k,g in enumerate(hb):
        tx,ty=px((g[0]+g[2])/2*S,(g[1]+g[3])/2*S)
        tag="房%d gx%d-%d gy%d-%d"%(k+1,round(g[0]),round(g[2]),round(g[1]),round(g[3]))
        dr.text((tx-40,ty+16),tag,font=FX,fill=(255,220,150))
    dr.text((OX,16),"%s  %d   粉=山体  橙=边界空房  蓝=河  灰=路  浅黄=场地"%(f["id"],f["year"]),font=FT,fill=(240,240,240))
    for gx in range(0,151,10):
        a=px(gx*S,0); dr.text((a[0]-9,OY-24),str(gx),font=FS,fill=(220,220,220))
        dr.line([(a[0],OY),(a[0],OY+H*SC)],fill=(255,255,255),width=1)
    for gy in range(0,113,10):
        a=px(0,gy*S); dr.text((OX-38,a[1]-8),str(gy),font=FS,fill=(220,220,220))
        dr.line([(OX,a[1]),(OX+W*SC,a[1])],fill=(255,255,255),width=1)
    p="lab/_shots/plan_%s.png"%f["id"]; im.save(p); print(p,im.size)
for i in (0,4): render(i)
