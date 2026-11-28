import sys,json
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8")); S=32
f=d["frames"][0]
for s in f["shapes"]:
    if s.get("label") in ("崖","坡肩","围栏","空房"):
        r=s.get("rect")
        if r: print(s.get("label"), s.get("id"), "rect",r, "gx%d-%d gy%d-%d"%(r[0]//S,(r[0]+r[2])//S,r[1]//S,(r[1]+r[3])//S),"solid",s.get("solid"))
        else:
            p=s.get("points") or []
            xs=[q[0] for q in p]; ys=[q[1] for q in p]
            print(s.get("label"), s.get("id"), "poly", len(p), "gx%d-%d gy%d-%d"%(min(xs)//S,max(xs)//S,min(ys)//S,max(ys)//S),"solid",s.get("solid"))
