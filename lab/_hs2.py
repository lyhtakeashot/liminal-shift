# -*- coding: utf-8 -*-
import json,sys
sys.stdout.reconfigure(encoding="utf-8")
S=32
d=json.load(open("data/frames.json",encoding="utf-8"))
f=d["frames"][0]
for s in f["shapes"]:
    t=s.get("type",""); L=s.get("label","")
    if t=="house" or "house" in t:
        r=s.get("rect") or []
        print("house shape:", s.get("_id"), "label=",L, "bbox gx", r[0]//S, (r[0]+r[2])//S, "gy", r[1]//S, (r[1]+r[3])//S)
h=json.load(open("_ref/houses/houses_data.json",encoding="utf-8"))
print("houses_data keys:", list(h)[:8] if isinstance(h,dict) else type(h))
items = h.get("houses") if isinstance(h,dict) else h
for e in items[:12]:
    print("HD:", e.get("id"), e.get("pos"), e.get("w"), e.get("h"), e.get("frame"))
