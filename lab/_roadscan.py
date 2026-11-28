import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
fr=[f for f in d["frames"] if f["id"]=="a5_2026"][0]
S=32
for i,s in enumerate(fr["shapes"]):
    lab=str(s.get("label",""))
    if "路" not in lab: continue
    t=s.get("type")
    if t=="rect":
        r=s["rect"]
        if r[1]<=52*S<r[1]+r[3]:
            print(i,"rect",lab,r,"-> x",r[0]//S,"..",(r[0]+r[2])//S-1,"y",r[1]//S,"..",(r[1]+r[3])//S-1)
    else:
        xs=[p[0] for p in s["points"]]; ys=[p[1] for p in s["points"]]
        if min(ys)<=52*S<=max(ys):
            print(i,"poly",lab,"x",min(xs)//S,"..",max(xs)//S,"y",min(ys)//S,"..",max(ys)//S,"pts",len(s["points"]))
