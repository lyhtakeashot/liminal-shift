import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
for fr in d["frames"]:
    if fr["id"] not in ("a4_2001","a5_2026"): continue
    print("==",fr["id"])
    for s in fr["shapes"]:
        if s.get("label") not in ("崖","隧道"): continue
        pts=s["points"]; xs=[p[0]/32 for p in pts]; ys=[p[1]/32 for p in pts]
        print("  ",s.get("label"),"pts",len(pts),"x",round(min(xs),1),round(max(xs),1),"y",round(min(ys),1),round(max(ys),1))
