import json,sys
sys.stdout.reconfigure(encoding="utf-8")
fr=json.load(open("data/frames.json",encoding="utf-8"))["frames"]
for f in fr:
    for z in f.get("hearsay",[]) or []:
        print(f["id"], z.get("at"), z.get("radius"), z.get("scene"), str(z.get("lines",[]))[:40])
