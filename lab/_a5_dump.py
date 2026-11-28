import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
fr=[f for f in d["frames"] if f["id"]=="a5_2026"][0]
for i,s in enumerate(fr.get("shapes",[])):
    print(i, s.get("label"), s.get("kind"), "r=",s.get("r"), "solid=",s.get("solid"),
          "center=",s.get("center"), "pts=",len(s.get("points",[]) or []))
print("--- rects")
for i,r in enumerate(fr.get("solid_rects",[])[:20]): print(i,r)
