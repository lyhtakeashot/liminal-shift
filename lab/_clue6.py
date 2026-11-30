import re,sys,json
sys.stdout.reconfigure(encoding="utf-8")
s=open("scripts/diary_texts.gd",encoding="utf-8").read()
print("book() has zhou_ledger:", '"zhou_ledger":' in s)
print("evidence_for present:", "func evidence_for" in s)
d=json.load(open("data/frames.json",encoding="utf-8"))
a5=[f for f in d["frames"] if f["id"]=="a5_2026"][0]
for h in a5["hotspots"]:
    print("  hotspot",h["pos"],h["title"],"diary=",repr(h.get("diary","")))
