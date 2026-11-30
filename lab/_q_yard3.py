import sys, json
sys.stdout.reconfigure(encoding="utf-8")
arr=json.load(open("_ref/houses/houses_data.json",encoding="utf-8"))
print("COUNT",len(arr),"KEYS",list(arr[0]))
for h in arr:
    hid=h.get("id") or h.get("name")
    w=h.get("wings")
    if hid and ("shen" in hid or "zheng" in hid):
        print("--",hid,"wings",w,"lot",h.get("lot"),"gate",h.get("gate"),"doors",h.get("doors"))
        print("   partitions",h.get("partitions"),"demolished",h.get("demolished"))
