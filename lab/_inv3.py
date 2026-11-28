import json,io,sys
sys.stdout.reconfigure(encoding="utf-8")
fr=json.load(io.open("data/frames.json",encoding="utf-8"))
for f in fr["frames"]:
    hs=[s for s in f["shapes"] if s.get("type")=="house"]
    print("==",f["id"],"houses:",len(hs))
    for s in hs:
        print("   ",{k:s[k] for k in s if k!="shape"})
