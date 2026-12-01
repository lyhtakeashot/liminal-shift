import json, sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
for i,fr in enumerate(d["frames"]):
    for s in fr.get("shapes",[]):
        if "槐" in str(s.get("label","")):
            print(f'[{i}] {fr["id"]} keys={sorted(s.keys())} solid={s.get("solid")} r={s.get("radius")}')
