import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
for fr in d["frames"]:
    for h in fr.get("hotspots",[]):
        if h.get("diary"):
            print(fr["id"], h.get("title"), h.get("diary"), h.get("pos"), h.get("reach"))
