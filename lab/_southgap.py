import sys,json
sys.stdout.reconfigure(encoding="utf-8")
S=32
hd=json.load(open("_ref/houses/houses_data.json",encoding="utf-8"))
if isinstance(hd,dict): hd=hd.get("houses",hd)
d=json.load(open("data/frames.json",encoding="utf-8"))
for fr in d["frames"]:
    rows=[]
    for s in fr["shapes"]:
        if s.get("type")=="house":
            lots=[h.get("lot") for h in hd if h.get("id")==s.get("id")]
            if lots and lots[0]:
                lx,ly,lw,lh=lots[0]
                rows.append((s.get("id"),ly//S,(ly+lh)//S-1,lx//S,(lx+lw)//S-1))
    rows.sort(key=lambda r:-r[2])
    print(fr["id"],"最深三个:",rows[:3])
