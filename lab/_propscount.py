import json,io,glob,os
for p in glob.glob("data/*.json"):
    try:
        d=json.load(io.open(p,encoding="utf-8"))
    except Exception: continue
    if isinstance(d,dict) and ("props" in d or "items" in d):
        print(p, list(d.keys())[:6], "props=", len(d.get("props",[])))
