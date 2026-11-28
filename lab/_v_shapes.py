import sys,json
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
for f in d["frames"]:
    if f["id"] not in ("a4_2001","a5_2026"): continue
    print("==",f["id"])
    for i,s in enumerate(f.get("shapes",[])):
        lab=s.get("label","")
        if s.get("type")=="circle" and ("槐" in lab or s.get("radius",0)>=40):
            print(f"  shapes[{i}] type=circle label={lab!r} center={s.get('center')} r={s.get('radius')} solid={s.get('solid')} color={s.get('color')}")
