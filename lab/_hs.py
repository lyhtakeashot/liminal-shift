import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("_ref/houses/houses_data.json",encoding="utf-8"))
for h in d:
    if h["id"] in ("shen_a4","shen_a5","mill_a2","mill_a3"):
        print(h["id"],h["name"],"lot",h["lot"])
        print("   wings",h["wings"][:4])
        print("   doors",h["doors"][:4],"gate",h["gate"])
