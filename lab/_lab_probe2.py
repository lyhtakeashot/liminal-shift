# -*- coding: utf-8 -*-
import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
f=d["frames"][0]
print("frame keys:", list(f.keys()))
labs={}
for s in f["shapes"]:
    labs[s.get("label","(none)")]=labs.get(s.get("label","(none)"),0)+1
print("a1 labels:", labs)
# 崖/围栏 的 bbox
for s in f["shapes"]:
    if s.get("label") in ("崖","围栏"):
        pts=s.get("points") or []
        xs=[p[0] for p in pts]; ys=[p[1] for p in pts]
        if xs:
            print(s["label"], "n=",len(pts), "bbox=", (min(xs)//32, min(ys)//32, max(xs)//32, max(ys)//32), "solid=",s.get("solid"))
