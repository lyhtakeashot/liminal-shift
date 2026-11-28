import sys,json
sys.stdout.reconfigure(encoding="utf-8")
S=32
d=json.load(open("data/frames.json",encoding="utf-8"))
hd=json.load(open("_ref/houses/houses_data.json",encoding="utf-8"))
if isinstance(hd,dict): hd=hd.get("houses",hd)
lots={}
for h in hd:
    if isinstance(h,dict) and "id" in h:
        lots[h["id"]]=h.get("lot")
def spans(shape):
    """把崖多边形按行栅格化成 (gy -> (xmin,xmax)) 覆盖格"""
    ys=[p[1]//S for p in shape["points"]]
    out={}
    if len(shape["points"])==4 and len(set(p[1] for p in shape["points"]))==2:
        gy0,gy1=min(ys),max(ys); xs=[p[0]//S for p in shape["points"]]
        for gy in range(gy0,gy1): out[gy]=(min(xs),max(xs)-1)
        return out
    pts=shape["points"]; n=len(pts)
    for gy in range(min(ys),max(ys)):
        y=gy*S+16; xs=[]
        for i in range(n):
            x1,y1=pts[i]; x2,y2=pts[(i+1)%n]
            if (y1<=y<y2) or (y2<=y<y1):
                xs.append(x1+(y-y1)*(x2-x1)/(y2-y1))
        if len(xs)>=2: out[gy]=(int(min(xs)//S),int(max(xs)//S)-1)
    return out
bad=[]
for fr in d["frames"]:
    cells={}
    for s in fr["shapes"]:
        if s.get("label")=="崖":
            for gy,(a,b) in spans(s).items():
                cells.setdefault(gy,[]).append((a,b))
    for s in fr["shapes"]:
        if s.get("type")!="house": continue
        hid=s.get("id"); lot=lots.get(hid)
        if not lot: 
            bad.append((fr["id"],hid,"no-lot")); continue
        lx,ly,lw,lh=lot
        gx0,gy0=lx//S,ly//S; gx1,gy1=(lx+lw)//S-1,(ly+lh)//S-1
        for gy in range(gy0,gy1+1):
            for (a,b) in cells.get(gy,[]):
                if not (gx1< a or gx0> b):
                    bad.append((fr["id"],hid,"OVERLAP",gy,gx0,gx1,a,b)); break
print("LOT_OVERLAP:", bad if bad else "none")
