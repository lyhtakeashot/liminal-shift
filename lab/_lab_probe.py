# -*- coding: utf-8 -*-
import json, sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
frames=d["frames"]
for f in frames:
    labs={}
    for s in f.get("shapes",[]):
        L=s.get("label","")
        if L in ("崖","山","围栏","空房","院"): labs[L]=labs.get(L,0)+1
    print(f["id"], labs, "shapes=",len(f.get("shapes",[])))
