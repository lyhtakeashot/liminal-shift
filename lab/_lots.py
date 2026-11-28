import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("_ref/houses/houses_data.json",encoding="utf-8"))
items=d if isinstance(d,list) else d.get("houses",[])
for it in items:
    i=str(it.get("id",""))
    if i in ("lu_house","lu_a2","lu_a3","zhou_house","zhou_a4","shen_a1","zheng_a4"):
        print(i, "lot",it.get("lot"), "wings",it.get("wings"))
