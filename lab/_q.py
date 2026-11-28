import sys,json
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
S=32
for f in d["frames"]:
    cl=[s for s in f["shapes"] if s.get("label")=="崖"]
    hs=[s for s in f["shapes"] if s.get("label")=="空房"]
    def b(s):
        r=s.get("rect") or [0,0,0,0]
        return "gx%d-%d gy%d-%d"%(r[0]//S,(r[0]+r[2])//S,r[1]//S,(r[1]+r[3])//S)
    print(f["id"], "崖%d"%len(cl), "空房%d"%len(hs))
    for s in hs: print("   ", s.get("id"), b(s))
