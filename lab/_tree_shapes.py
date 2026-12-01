import json,sys
sys.stdout.reconfigure(encoding="utf-8")
fr=json.load(open("data/frames.json",encoding="utf-8"))["frames"]
for f in fr:
    for i,s in enumerate(f.get("shapes",[])):
        lab=str(s.get("label",""))
        if "槐" in lab or "环" in lab or "岛" in lab:
            print(f["id"], i, lab, s.get("type"), s.get("center"), s.get("radius"), s.get("color"), "solid=",s.get("solid"))
