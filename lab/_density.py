# -*- coding: utf-8 -*-
import json,sys
sys.stdout.reconfigure(encoding="utf-8")
S=32
d=json.load(open("data/frames.json",encoding="utf-8"))
for f in d["frames"]:
    hs=[(s["id"], s["pos"][0]//S, s["pos"][1]//S) for s in f["shapes"] if s.get("type")=="house"]
    hs.sort(key=lambda t:t[1])
    print(f["id"], "houses:", hs)
# 按 10 格列带统计「有内容的 shape 数」（含房屋/田/道具/热点）
f=d["frames"][0]
import collections
band=collections.Counter()
for s in f["shapes"]:
    L=s.get("label","")
    if L in ("崖","空房","坡肩","围栏"): continue
    pts=s.get("points") or []
    if len(pts)>=3: x=pts[0][0]
    else:
        r=s.get("rect") or [0,0,0,0]; x=r[0]+r[2]/2
    band[int(x/S)//10*10]+=1
for h in f["hotspots"]:
    band[int(h["at"][0]/S)//10*10]+=1
print("a1 每 10 格列带的内容条数:", dict(sorted(band.items())))
