import json, io, sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
for i,fr in enumerate(d["frames"]):
    hs=fr.get("hotspots",[]) or []
    trees=[h for h in hs if "槐" in str(h.get("label",""))]
    print(f'[{i}] {fr.get("id")} hotspots={len(hs)} tree={trees}')
    print(f'      size={fr.get("size")}')
