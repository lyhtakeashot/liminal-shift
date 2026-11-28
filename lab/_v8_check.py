import json
f=json.load(open("data/frames.json",encoding="utf-8"))
fr={x["id"]:x for x in f["frames"]}
for fid in ("a4_2001","a5_2026"):
    for s in fr[fid]["shapes"]:
        if s.get("type")=="polygon" and len(s.get("points",[]))>8:
            pts=s["points"]
            print(fid, s.get("label"), len(pts), "pts")
            xs=[p[0] for p in pts]; ys=[p[1] for p in pts]
            print("   bbox", min(xs),min(ys),max(xs),max(ys))
            on=sum(1 for p in pts if p[0]%32==0 and p[1]%32==0)
            print("   顶点在32格点上的:", on, "/", len(pts))
