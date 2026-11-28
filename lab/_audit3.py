import sys, json
sys.stdout.reconfigure(encoding="utf-8")
fr=json.load(open("data/frames.json",encoding="utf-8"))
tot=0
for f in fr["frames"]:
    h=f.get("hearsay")
    if not h: continue
    for z in (h if isinstance(h,list) else h.get("zones",[])):
        tot+=1
        print(f["id"], z.get("who"), z.get("at"), "radius", z.get("radius"))
print("total zones", tot)
