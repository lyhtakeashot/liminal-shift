import sys,json
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
f=d["frames"][0]
print("keys:",list(f.keys()))
print("hotspot sample:",json.dumps(f["hotspots"][0],ensure_ascii=False)[:200])
