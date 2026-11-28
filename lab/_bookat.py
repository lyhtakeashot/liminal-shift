import json,io
d=json.load(io.open("data/frames.json",encoding="utf-8"))
for f in d["frames"]:
    for h in f.get("hotspots",[]):
        if h.get("diary"):
            print(f["id"], h.get("title"), h.get("at"), h["diary"])
