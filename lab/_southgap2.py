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
            for h in hd:
                if h.get("id")==s.get("id") and h.get("lot"):
                    lx,ly,lw,lh=h["lot"]
                    ax,ay=s["pos"][0]+lx, s["pos"][1]+ly
                    rows.append((s.get("id"),ay//S,(ay+lh)//S-1,ax//S,(ax+lw)//S-1))
    rows.sort(key=lambda r:-r[2])
    print(fr["id"],"最深的房屋 lot:",rows[:3])
