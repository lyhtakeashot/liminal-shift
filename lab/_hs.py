import json,io,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
for i,f in enumerate(d["frames"]):
    print(f"[{i}] {f.get('id')} year={f.get('year')}")
    for h in f.get("hotspots",[]):
        print("    ", h.get("id"), "|", h.get("label"), "|", h.get("pos"), "r=",h.get("radius"), h.get("type"))
