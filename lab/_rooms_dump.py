import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("_ref/houses/houses_data.json",encoding="utf-8"))
hs=d["houses"] if isinstance(d,dict) and "houses" in d else d
for h in (hs if isinstance(hs,list) else hs.values()):
    hid=h.get("id")
    if hid not in ("school_a5","shen_a3","shen_a5","school_a4"): continue
    print(f"== {hid} lot={h.get('lot')} wings={h.get('wings')} roofless={h.get('roofless')}")
    print("   doors",h.get("doors"),"gate",h.get("gate"))
    for r in h.get("rooms",[]):
        print("   room",r)
