import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
S=32
for fr in d["frames"]:
    segs=[]
    for s in fr["shapes"]:
        lab=str(s.get("label",""))
        if "路" not in lab: continue
        if s.get("type")=="rect":
            r=s["rect"]; segs.append("rect x%d..%d y%d..%d"%(r[0]//S,(r[0]+r[2])//S-1,r[1]//S,(r[1]+r[3])//S-1))
        else:
            xs=[p[0] for p in s["points"]]; ys=[p[1] for p in s["points"]]
            segs.append("poly x%d..%d y%d..%d"%(min(xs)//S,max(xs)//S,min(ys)//S,max(ys)//S))
    print(fr["id"], " | ".join(segs))
