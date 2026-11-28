# -*- coding: utf-8 -*-
import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
S=32
d=json.load(open("data/frames.json",encoding="utf-8"))
f=d["frames"][0]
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
    p=h.get("pos") or h.get("at") or [0,0]
    band[int(p[0]/S)//10*10]+=1
for k in sorted(band): print("gx%3d-%3d  %3d" % (k,k+9,band[k]))
