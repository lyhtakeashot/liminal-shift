import sys,json
sys.stdout.reconfigure(encoding="utf-8")
S=32
d=json.load(open("data/frames.json",encoding="utf-8"))
hd={h["id"]:h for h in json.load(open("_ref/houses/houses_data.json",encoding="utf-8"))}
def cells(s):
    p=s["points"]; xs=[q[0] for q in p]; ys=[q[1] for q in p]
    x0,x1=min(xs)//S,max(xs)//S; y0,y1=min(ys)//S,max(ys)//S
    out=set()
    # 用射线法逐格判内
    def inside(px,py):
        c=False
        for i in range(len(p)):
            xa,ya=p[i]; xb,yb=p[i-1]
            if ((ya>py)!=(yb>py)) and (px < (xb-xa)*(py-ya)/(yb-ya)+xa): c=not c
        return c
    for gy in range(y0,y1+1):
        for gx in range(x0,x1+1):
            if inside(gx*S+S/2, gy*S+S/2): out.add((gx,gy))
    return out
bad=0
for f in d["frames"]:
    cliff=set()
    for s in f["shapes"]:
        if s.get("label")=="崖": cliff |= cells(s)
    for s in f["shapes"]:
        if s.get("type")=="house":
            h=hd.get(s.get("id",""))
            if not h or not h.get("lot"): continue
            dx,dy,w,hh=h["lot"]; px,py=s["pos"]
            hx0,hx1=(px+dx*S)//S,(px+dx*S)//S+w; hy0,hy1=(py+dy*S)//S,(py+dy*S)//S+hh
            prot={(gx,gy) for gx in range(hx0-2,hx1+2) for gy in range(hy0-2,hy1+2)}
            ov=cliff&prot
            if ov: print(f["id"],s["id"],"OVERLAP",len(ov)); bad+=1
    for h in f["hotspots"]:
        gx,gy=h["pos"][0]//S,h["pos"][1]//S
        if (gx,gy) in cliff: print(f["id"],"hotspot in cliff",h["title"]); bad+=1
    print(f["id"],"cliff cells",len(cliff))
print("BAD",bad)
