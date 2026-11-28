import json,io
d=json.load(io.open("data/frames.json",encoding="utf-8"))
for f in d["frames"]:
    for h in f.get("hotspots",[]):
        if h.get("diary"):
            print(f["id"], json.dumps(h,ensure_ascii=False))
