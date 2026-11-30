import sys, json
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("_ref/houses/houses_data.json",encoding="utf-8"))
houses = d["houses"] if isinstance(d,dict) and "houses" in d else d
def show(k):
    h=houses[k]
    print("==",k,"wings=",h.get("wings"),"lot=",h.get("lot"),"gate=",h.get("gate"),"doors=",h.get("doors"))
    print("   partitions=",h.get("partitions"))
    print("   demolished=",h.get("demolished"))
for k in houses:
    if "shen" in k or "zheng" in k:
        show(k)
