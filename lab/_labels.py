import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
fr=[f for f in d["frames"] if f["id"]=="a5_2026"][0]
c=collections.Counter(s.get("label","") for s in fr["shapes"])
print("a5 labels:", dict(c))
# hotspot 标签
print("hotspots:", [h.get("name") or h.get("label") for h in fr.get("hotspots",[])][:20])
