import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
fr=[f for f in d["frames"] if f["id"]=="a5_2026"][0]
print("keys:",list(fr.keys()))
for k,v in fr.items():
    if isinstance(v,list) and v and isinstance(v[0],dict) and ("label" in v[0] or "name" in v[0]):
        print("==",k,len(v))
        for it in v:
            lab=it.get("label") or it.get("name")
            if lab and any(s in str(lab) for s in ("超","小","玩","店","屋","房","校")):
                print("  ",it)
