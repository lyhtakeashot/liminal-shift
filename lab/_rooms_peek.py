import sys,json
sys.stdout.reconfigure(encoding="utf-8")
hs={h["id"]:h for h in json.load(open("_ref/houses/houses_data.json",encoding="utf-8"))}
d=hs["shen_a5"]
print("lot",d["lot"],"wings",d["wings"])
print("partitions",d["partitions"])
print("doors",d["doors"],"gate",d["gate"])
print("rooms:")
for r in d["rooms"]: print("  ",r)
