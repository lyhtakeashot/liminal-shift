import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
for fr in d["frames"]:
    if fr["id"] not in ("a2_1951","a3_1976"): continue
    print("==",fr["id"])
    for s in fr["shapes"]:
        if not s.get("solid"): continue
        if s.get("type")=="rect":
            x,y,w,h=s["rect"]
            if 4300<=x<=4400:
                print("   rect",x,y,w,h,s.get("label",""),s.get("note",""))
