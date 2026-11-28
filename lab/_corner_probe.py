import sys,json
sys.stdout.reconfigure(encoding="utf-8")
S=32
d=json.load(open("data/frames.json",encoding="utf-8"))
hd={h["id"]:h for h in json.load(open("_ref/houses/houses_data.json",encoding="utf-8"))}
def cellbox(x,y,lot):
    dx,dy,w,h=lot
    return ((x+dx*S)//S,(y+dy*S)//S,(x+dx*S)//S+w,(y+dy*S)//S+h)
SW=(13,26,76,89); SE=(99,134,76,89)
for f in d["frames"]:
    hb=[]
    for s in f["shapes"]:
        if s.get("type")=="house":
            h=hd.get(s.get("id",""))
            if h and h.get("lot"): hb.append((s.get("id"),cellbox(*s["pos"],h["lot"])))
    for name,(x0,x1,y0,y1) in (("SW",SW),("SE",SE)):
        hits=[]
        for sid,(a,b,c,e) in hb:
            if not (c<x0 or a>x1 or e<y0 or b>y1): hits.append((sid,a,b,c,e))
        print(f["id"],name,"house hits:",hits if hits else "none")
