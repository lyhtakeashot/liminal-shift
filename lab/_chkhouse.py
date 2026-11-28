import sys,json
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
fr=[f for f in d["frames"] if f["id"]=="a5_2026"][0]
for s in fr["shapes"]:
    if str(s.get("type"))=="house":
        print(s.get("id"), s.get("rect"), s.get("pos"), s.get("label"))
print("start_pos",fr.get("start_pos"))
