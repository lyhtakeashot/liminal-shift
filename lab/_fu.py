import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("_ref/houses/houses_data.json",encoding="utf-8"))
print("total houses",len(d))
for h in d:
    if h.get("id") in ("school","mill_a3"):
        print("==",h["id"],h.get("name"),"lot",h.get("lot"))
        for fu in h.get("furniture",[]):
            if h.get("id")=="school" and not fu.get("clue"):
                print("   ",fu.get("name"),fu.get("rect"),"clue",fu.get("clue"))
        if h.get("id")=="mill_a3":
            for fu in h.get("furniture",[]):
                print("   ",fu.get("name"),fu.get("rect"),"clue",fu.get("clue"))
