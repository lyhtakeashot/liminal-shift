import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
tot=0
for f in d["frames"]:
    hs=f.get("hotspots",[]) or []
    kinds={}
    for h in hs: kinds[h.get("kind","?")]=kinds.get(h.get("kind","?"),0)+1
    tot+=len(hs)
    print(f["id"], "hotspots=",len(hs), kinds, "diary=",sum(1 for h in hs if h.get('diary')))
print("TOTAL hotspots =",tot)
print("hearsay zones =", sum(len(f.get("hearsay",[]) or []) for f in d["frames"]))
