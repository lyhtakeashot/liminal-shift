import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
for fr in d["frames"]:
    for s in fr["shapes"]:
        if s.get("label") in ("路标","坝"):
            r=s.get("rect",[0,0,0,0])
            print(fr["id"], s.get("label"), [r[0]//32, r[1]//32, r[2]//32, r[3]//32])
