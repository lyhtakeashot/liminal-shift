import json,sys,io
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
d=json.load(open("_ref/houses/houses_data.json",encoding="utf-8"))
for it in d:
    if it.get("id")=="mill_a3":
        for f in it["furniture"]:
            s=json.dumps(f,ensure_ascii=False)
            if "hidden_until" in s or "龛" in s or "账桌" in s or "砖" in s:
                print(s)
        print("rooms:",it["rooms"])
        print("partitions:",it.get("partitions"))
