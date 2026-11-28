import json
d=json.load(open("data/frames.json",encoding="utf-8"))
f=d["frames"][0]
from collections import Counter
c=Counter()
for s in f["shapes"]:
    if "note" in s: c[s["note"][:28]]+=1
print("note-bearing shapes in a1:",sum(c.values()))
for k,v in c.items(): print("  ",v,k)
print()
for s in f["shapes"]:
    if s["type"]=="house" and str(s.get("id","")).startswith("empty_"): print("HOUSE ENTRY",json.dumps(s,ensure_ascii=False))
print()
for s in f["shapes"]:
    if s.get("label")=="山": print("MTN",json.dumps(s,ensure_ascii=False)[:200]); break
print()
n=0
for h in f.get("hotspots",[]):
    if "门锁着" in str(h.get("title","")): print("HOTSPOT",json.dumps(h,ensure_ascii=False)[:220]); n+=1
print("hotspots keys sample:",list(f["hotspots"][0].keys()))
