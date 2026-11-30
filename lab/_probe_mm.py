import json,subprocess,collections
raw=subprocess.run(["git","show","HEAD:data/frames.json"],capture_output=True,check=True).stdout
d=json.loads(raw.decode("utf-8"))
for f in d["frames"]:
    types=collections.Counter(s.get("type") for s in f["shapes"])
    labels=collections.Counter(s.get("label","") for s in f["shapes"] if s.get("label"))
    print(f["id"], dict(types))
    print("   labels:", dict(labels))
print("start:", d["start_frame"], d["start_pos"], d["world"])
