import json, sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
for i,fr in enumerate(d["frames"]):
    out=[]
    for s in fr.get("shapes",[]):
        lab=str(s.get("label",""))
        if "槐" in lab or "树" in lab:
            out.append((lab, s.get("type"), s.get("center"), s.get("radius"), s.get("points") and len(s["points"])))
    print(f'[{i}] {fr.get("id")}: {out}')
