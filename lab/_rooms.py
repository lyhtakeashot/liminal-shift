import json, sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("_ref/houses/houses_data.json",encoding="utf-8"))
for h in d:
    if h.get("id") in ("school","shen_a3"):
        print(f'=== {h["id"]} ===')
        for r in h.get("rooms",[])[:40]:
            print("   ", r)
