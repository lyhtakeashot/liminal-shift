import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("_ref/houses/houses_data.json",encoding="utf-8"))
h=[x for x in d if x["id"]=="school"][0]
f=h["furniture"]
print("furniture:", len(f), " rooms:", len(h.get("rooms") or []))
c=collections.Counter(x["name"] for x in f)
for name,n in c.most_common(200):
    ex=[x for x in f if x["name"]==name][0]
    flag="CLUE" if ex.get("clue") else "    "
    print(f"{flag} {name:14s} x{n:<3d} rect={ex['rect']} short={ex.get('short','-')}")
print("--- rooms ---")
for r in (h.get("rooms") or [])[:12]:
    print("  ", r)
