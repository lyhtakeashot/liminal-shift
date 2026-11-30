import json,subprocess
raw=subprocess.run(["git","show","HEAD:data/frames.json"],capture_output=True,check=True).stdout
d=json.loads(raw.decode("utf-8"))
for f in d["frames"]:
    print("==",f["id"],"ground",f.get("ground"))
    for s in f["shapes"]:
        if s["type"]=="rect" and s.get("road"): continue
        info={k:v for k,v in s.items() if k in ("type","label","solid","rect","color","center","radius","id","pos","road")}
        if s["type"]=="polygon": info["npts"]=len(s.get("points",[]))
        print("   ",ascii(json.dumps(info,ensure_ascii=True)))
    print("   hotspots:", [(h.get("title"),h.get("pos"),h.get("diary")) for h in f.get("hotspots",[])])
