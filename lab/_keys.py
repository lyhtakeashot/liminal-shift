import sys, json
sys.stdout.reconfigure(encoding="utf-8")
fr=json.load(open("data/frames.json",encoding="utf-8"))
f0=fr["frames"][0]
print("top keys:", list(f0.keys()))
for k in f0:
    if k in ("shapes","hotspots"): continue
    print(" ", k, "=", json.dumps(f0[k], ensure_ascii=False)[:200])
