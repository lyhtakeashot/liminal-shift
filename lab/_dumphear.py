import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
for fr in d["frames"]:
    for z in fr.get("hearsay",[]):
        print("##",fr["id"],z.get("scene"),z.get("at"))
        for i,l in enumerate(z.get("lines",[])):
            print("  %d: %s"%(i,l))
