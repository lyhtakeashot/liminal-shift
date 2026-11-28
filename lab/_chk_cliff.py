import sys,json
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
fr=[f for f in d["frames"] if f["id"]=="a5_2026"][0]
for i,s in enumerate(fr["shapes"]):
    if s.get("label")=="崖":
        print(i, "keys=",sorted(s.keys()), "pts=",len(s.get("points",[])), "note=",s.get("note","")[:28])
