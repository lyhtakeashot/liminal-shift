import json,sys
sys.stdout.reconfigure(encoding="utf-8")
S=32
d=json.load(open("data/frames.json",encoding="utf-8"))
fr=[f for f in d["frames"] if f["id"]=="a5_2026"][0]
for s in fr["shapes"]:
    if s.get("road"):
        print("road",s.get("rect") or "poly",s.get("label"))
    if s.get("label")=="隧道":
        xs=[p[0] for p in s["points"]]; ys=[p[1] for p in s["points"]]
        print("tunnel",min(xs),max(xs),min(ys),max(ys),s.get("note"))
