import json,sys
from collections import Counter
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8")); S=32
fr=[f for f in d["frames"] if f["id"]=="a3_1976"][0]
R=set()
for s in fr["shapes"]:
    if "路" not in str(s.get("label","")): continue
    if s.get("type")=="rect":
        r=s["rect"]; x0=r[0]//S; y0=r[1]//S
        x1=(r[0]+max(r[2],32))//S; y1=(r[1]+max(r[3],32))//S
        for y in range(y0,y1+1):
            for x in range(x0,x1+1): R.add((x,y))
rowc=Counter(y for x,y in R); band={y for y,c in rowc.items() if c>50}
print("主路行",sorted(band))
xs=sorted(x for x,y in R if y in band); print("范围",xs[0],"..",xs[-1])
br=sorted({x for (x,y) in R if y not in band and any((x,yy) in R for yy in band)})
print("分支列",br)
