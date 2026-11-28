import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
f=d["frames"][0]
rs=[(s["rect"][2]*s["rect"][3], s) for s in f["shapes"] if s["type"]=="rect"]
rs.sort(key=lambda t:-t[0])
for a,s in rs[:8]:
    print(a, s["rect"], "label=",s.get("label"), "road=",s.get("road"), "solid=",s.get("solid"), "color=",s.get("color"))
print("y 范围分布：")
from collections import Counter
c=Counter(s["rect"][1]//32 for s in f["shapes"] if s["type"]=="rect")
print(sorted(c.items())[:20])
