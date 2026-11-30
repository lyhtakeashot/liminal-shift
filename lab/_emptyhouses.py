import sys,json
sys.stdout.reconfigure(encoding="utf-8")
hs={h["id"]:h for h in json.load(open("_ref/houses/houses_data.json",encoding="utf-8"))}
for hid in ["shen_a5","shen_a1","zheng_a4","lu_a2"]:
    h=hs[hid]
    print("==",hid,"rooms:",[r[4] for r in h["rooms"]][:8])
    from collections import Counter
    c=Counter(f.get("name") for f in h["furniture"])
    for n,k in c.most_common(20):
        print(f"   {n:10s} x{k}")
