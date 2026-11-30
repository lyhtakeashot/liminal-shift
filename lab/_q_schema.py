import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("_ref/art/_assets_extra/props_extra.json",encoding="utf-8"))
for want in ("F01","A145","R01"):
    ex=[p for p in d["props"] if p.get("code")==want][0]
    print("---",want)
    print(json.dumps(ex,ensure_ascii=False,indent=1))
