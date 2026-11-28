# -*- coding: utf-8 -*-
import json,subprocess,sys
sys.stdout.reconfigure(encoding="utf-8")
old=json.loads(subprocess.run(["git","show","c6b951b:data/frames.json"],capture_output=True,text=True,encoding="utf-8").stdout)
new=json.load(open("data/frames.json",encoding="utf-8"))
for i,(a,b) in enumerate(zip(old["frames"],new["frames"])):
    oa={(h.get("at") or [0,0])[0]//32,(h.get("at") or [0,0])[1]//32} if False else None
    A=[(h.get("at"),h.get("label") or h.get("title") or h.get("id")) for h in a["hotspots"]]
    B=[(h.get("at"),h.get("label") or h.get("title") or h.get("id")) for h in b["hotspots"]]
    added=[x for x in B if x not in A]
    print(a["id"], "old",len(A),"new",len(B),"added:",added)
