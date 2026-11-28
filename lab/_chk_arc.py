import json,sys
sys.stdout.reconfigure(encoding="utf-8")
S=32
d=json.load(open("data/frames.json",encoding="utf-8"))
for fr in d["frames"]:
    cliffs=[s for s in fr["shapes"] if s.get("label")=="崖"]
    print(fr["id"],"崖数=",len(cliffs))
    for s in cliffs:
        pts=s["points"]; xs=[p[0]/S for p in pts]; ys=[p[1]/S for p in pts]
        print("   pts=%d bbox=(%.0f..%.0f, %.0f..%.0f)"%(len(pts),min(xs),max(xs),min(ys),max(ys)))
