import json,io
d=json.load(io.open("data/frames.json",encoding="utf-8"))
fr=d["frames"][3]
seen=set()
for s in fr.get("shapes",[]):
    k=(s.get("type","?"),s.get("solid",False),tuple(sorted(s.keys())))
    if k in seen: continue
    seen.add(k); print(k)
