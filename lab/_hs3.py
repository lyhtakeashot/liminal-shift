# -*- coding: utf-8 -*-
import json,sys
sys.stdout.reconfigure(encoding="utf-8")
S=32
d=json.load(open("data/frames.json",encoding="utf-8"))
f=d["frames"][0]
types={}
for s in f["shapes"]:
    types[s.get("type","(none)")]=types.get(s.get("type","(none)"),0)+1
print("a1 types:", types)
for s in f["shapes"]:
    t=s.get("type","")
    if t!="house": continue
    r=s.get("rect")
    if r and len(r)==4:
        print("house:", s.get("_id") or s.get("id"), "gx", r[0]//S, (r[0]+r[2])//S, "gy", r[1]//S, (r[1]+r[3])//S)
    else:
        pts=s.get("points") or []
        if pts:
            xs=[p[0] for p in pts]; ys=[p[1] for p in pts]
            print("house poly:", s.get("_id") or s.get("id"), "gx", min(xs)//S, max(xs)//S, "gy", min(ys)//S, max(ys)//S)
