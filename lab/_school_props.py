import sys,json,os,glob
sys.stdout.reconfigure(encoding="utf-8")
houses={h["id"]:h for h in json.load(open("_ref/houses/houses_data.json",encoding="utf-8"))}
sch=houses["school"]
from collections import Counter
c=Counter((f.get("short") or f.get("name"), f["rect"][2], f["rect"][3]) for f in sch["furniture"])
print("school furniture kinds:", len(c), "total", sum(c.values()))
for (n,w,h),k in c.most_common(14):
    files=glob.glob(f"assets/village/props2/*{w}x{h}*.png")
    print(f"{k:3d}  {n:8s} {w}x{h}  props2候选{len(files)}")
