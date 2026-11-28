import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
for f in d["frames"]:
    if f["id"] in ("a2_1951","a3_1976"):
        print("==",f["id"],"hearsay:")
        for z in f.get("hearsay",[]): print("   ",z.get("scene"),z.get("at"),z.get("radius"))
