import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("_ref/houses/houses_data.json",encoding="utf-8"))
hs=d["houses"] if isinstance(d,dict) and "houses" in d else d
for h in (hs if isinstance(hs,list) else hs.values()):
    if h.get("id")!="school": continue
    fu=h.get("furniture",[])
    print("furniture count",len(fu))
    from collections import Counter
    c=Counter(f.get("name") for f in fu)
    for n,k in c.most_common(12): print(f"  {n} x{k}")
    # which furniture sits inside the field rect y>=19
    inside=[f for f in fu if f["rect"][1]>=19]
    print("in-field furniture",len(inside))
    cc=Counter(f.get("name") for f in inside)
    for n,k in cc.most_common(10): print(f"   FIELD {n} x{k}")
