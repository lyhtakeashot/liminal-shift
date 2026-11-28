import json,io,glob
for p in glob.glob("**/manifest*.json",recursive=True)+glob.glob("**/*manifest*.json",recursive=True):
    try: d=json.load(io.open(p,encoding="utf-8"))
    except Exception: continue
    if isinstance(d,dict) and "props" in d:
        print(p,"props=",len(d["props"]))
