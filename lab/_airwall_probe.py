import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
for f in d["frames"]:
    lab={}
    for s in f.get("shapes",[]):
        L=s.get("label","")
        if not L: continue
        lab.setdefault(L,[0,s.get("solid")])
        lab[L][0]+=1
    keep={k:v for k,v in lab.items() if any(w in k for w in ("河","路","田","树","井","山"))}
    print(f["id"], "world=",f.get("world_size"), "shapes=",len(f.get("shapes",[])))
    print("   ", keep)
