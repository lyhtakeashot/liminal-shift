# -*- coding: utf-8 -*-
import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
S=32
for f in d["frames"]:
    xs=[];ys=[]
    for h in f["hotspots"]:
        p=h.get("at") or h.get("pos") or [0,0]
        xs.append(p[0]/S); ys.append(p[1]/S)
    print(f["id"], "hotspots gx", round(min(xs),1),"-",round(max(xs),1), " gy", round(min(ys),1),"-",round(max(ys),1))
n=json.load(open("data/npc.json",encoding="utf-8"))
print("npc:", [(e["id"], e["pos"][0]/S, e["pos"][1]/S) for e in n])
