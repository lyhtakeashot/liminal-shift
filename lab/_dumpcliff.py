import sys,json
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
fr=d["frames"][4]
for s in fr["shapes"]:
    if s.get("label")=="崖":
        pts=s["points"]; xs=[p[0]//32 for p in pts]; ys=[p[1]//32 for p in pts]
        print(f'{s.get("note","")[:28]:30s} pts={len(pts):3d} gx {min(xs)}..{max(xs)}  gy {min(ys)}..{max(ys)}')
