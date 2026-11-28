import sys,json
sys.stdout.reconfigure(encoding="utf-8")
S=32
d=json.load(open("data/frames.json",encoding="utf-8"))
hd=json.load(open("_ref/houses/houses_data.json",encoding="utf-8"))
lots={h["id"]:h.get("lot") for h in hd}
print("house-data ids:", len(lots))
for f in d["frames"]:
    print("==",f["id"])
    for s in f["shapes"]:
        if s.get("type")=="house":
            x,y=s["pos"]; sid=s.get("id","")
            lot=lots.get(sid) or lots.get(sid.split("_")[0] if "_" in sid else sid)
            if lot: print("  %-10s pos gx%-3d gy%-3d lot %s -> gx%d-%d gy%d-%d"%(sid,x//S,y//S,lot,x//S,(x+lot[0])//S,y//S,(y+lot[1])//S))
            else: print("  %-10s pos gx%d gy%d lot ?"%(sid,x//S,y//S))
