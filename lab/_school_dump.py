import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("_ref/houses/houses_data.json",encoding="utf-8"))
hs=d["houses"] if isinstance(d,dict) and "houses" in d else d
ids=[h.get("id") for h in (hs if isinstance(hs,list) else hs.values())]
print("N=",len(ids)); print(ids)
for h in (hs if isinstance(hs,list) else hs.values()):
    if "school" in str(h.get("id")):
        print("== ",h.get("id"),"lot",h.get("lot"))
        for r in h.get("rooms",[]): print("   ",r)
