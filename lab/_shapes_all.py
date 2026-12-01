import json,sys
sys.stdout.reconfigure(encoding="utf-8")
fr={f["id"]:f for f in json.load(open("data/frames.json",encoding="utf-8"))["frames"]}
for fid in ("a1_1926","a5_2026"):
    print("==",fid)
    for i,s in enumerate(fr[fid].get("shapes",[])):
        pts=s.get("points") or []
        print(i, s.get("type"), repr(s.get("label")), s.get("color"), "solid=",s.get("solid"), "npts=",len(pts), "c=",s.get("center"), "r=",s.get("radius"))
