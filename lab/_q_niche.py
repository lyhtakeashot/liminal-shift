import json,sys
sys.stdout.reconfigure(encoding="utf-8")
houses=json.load(open("_ref/houses/houses_data.json",encoding="utf-8"))
for hid in ("mill_a3","mill_a2"):
    h=[x for x in houses if x.get("id")==hid][0]
    for f in h.get("furniture",[]):
        if "龛" in f.get("name",""):
            print(hid+":",json.dumps(f,ensure_ascii=False))
