import json, sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("_ref/houses/houses_data.json",encoding="utf-8"))
for h in d:
    for r in h.get("rooms",[]):
        nm=str(r[4]) if len(r)>4 else ""
        if "廊" in nm:
            print(f'{h["id"]:12s} {nm:10s} key={r[5] if len(r)>5 else "?"}')
