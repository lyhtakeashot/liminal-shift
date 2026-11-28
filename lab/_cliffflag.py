import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
fr=d["frames"][4]
for s in fr["shapes"]:
    if s.get("label") in ("崖","隧道"):
        print(s.get("label"),"type=",s.get("type"),"solid=",s.get("solid"),"color=",s.get("color"),"note=",s.get("note"))
