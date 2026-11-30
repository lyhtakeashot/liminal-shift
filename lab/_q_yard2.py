import sys, json
sys.stdout.reconfigure(encoding="utf-8")
raw=json.load(open("_ref/houses/houses_data.json",encoding="utf-8"))
print("TOPKEYS", list(raw)[:8] if isinstance(raw,dict) else type(raw))
if isinstance(raw,dict):
    k0=list(raw)[0]
    print("SAMPLE", k0, json.dumps(raw[k0], ensure_ascii=False)[:300])
