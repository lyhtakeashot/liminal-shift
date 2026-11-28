# -*- coding: utf-8 -*-
import json, io, itertools, glob
fr=json.load(io.open("data/frames.json",encoding="utf-8"))
hd=None
for p in glob.glob("data/*house*.json")+glob.glob("*.json"):
    try: x=json.load(io.open(p,encoding="utf-8"))
    except Exception: continue
    if isinstance(x,dict) and ("houses" in x or "shell" in x): hd=(p,x); break
print("houses_data=",hd[0] if hd else None)
if hd:
    x=hd[1]; print("keys=",list(x.keys())[:8])
    hs=x.get("houses") or x.get("shell") or {}
    if isinstance(hs,dict):
        k=list(hs)[0]; print("sample house key=",k,hs[k] if not isinstance(hs[k],dict) else list(hs[k].keys()))
    print("house count=",len(hs))
