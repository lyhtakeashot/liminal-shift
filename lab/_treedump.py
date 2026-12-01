import json, sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
for i,fr in enumerate(d["frames"]):
    rows=[]
    for s in fr.get("shapes",[]):
        lab=str(s.get("label",""))
        if any(k in lab for k in ("树","林","灌","木","槐","篱")):
            rows.append((lab,s.get("type"),s.get("radius"),s.get("rect"),s.get("solid")))
    print(f'[{i}] {fr["id"]}')
    for r in rows: print("    ",r)
