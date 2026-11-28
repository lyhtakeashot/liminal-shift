import json,sys
sys.stdout.reconfigure(encoding="utf-8")
from collections import Counter
d=json.load(open("data/frames.json",encoding="utf-8"))
f=d["frames"][0]
c=Counter()
for s in f["shapes"]:
    lab=s.get("label") or ("<无label road>" if s.get("road") else "<无label>")
    c[(lab,s.get("solid"))]+=1
for (lab,sol),n in c.most_common(30): print(f"{n:4d}  {lab!r:24s} solid={sol}")
print("--- 无 label 的形状样例 ---")
k=0
for s in f["shapes"]:
    if not s.get("label"):
        print(s.get("type"), s.get("rect") or (s.get("points") or [])[:3] or s.get("center"), "solid=",s.get("solid"), "road=",s.get("road"))
        k+=1
        if k>5: break
