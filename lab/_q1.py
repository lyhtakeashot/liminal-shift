import json,sys,io
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
d=json.load(open("_ref/houses/houses_data.json",encoding="utf-8"))
print("type",type(d).__name__,"len",len(d))
h0=d[0]
print("item keys:",sorted(h0.keys()))
for it in d:
    hid=str(it.get("id",""))
    if hid.startswith("lu") or hid.startswith("mill"):
        print("---",hid)
        for k in ("wings","doors","gate","demolished","roof","rooms","floors"):
            if k in it: print("   ",k,"=",str(it[k])[:160])
