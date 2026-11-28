import sys,json,hashlib
sys.stdout.reconfigure(encoding="utf-8")
S=32
d=json.load(open("data/frames.json",encoding="utf-8"))
for f in d["frames"]:
    print("==",f["id"])
    for s in f["shapes"]:
        if s.get("label")=="崖":
            p=s.get("points") or []
            xs=[q[0] for q in p]; ys=[q[1] for q in p]
            print("   gx%d-%d gy%d-%d  (%d pts) %s"%(min(xs)//S,max(xs)//S,min(ys)//S,max(ys)//S,len(p),s.get("note","")[:22]))
for n in ("plan_a5_2026.png",):
    b=open("lab/_shots/"+n,"rb").read()
    print(n,len(b),hashlib.sha256(b).hexdigest()[:16])
