import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
print("top keys:", list(d.keys()))
f=d["frames"][0]
print("frame keys:", list(f.keys()))
for k,v in f.items():
    if k!="shapes": print(" ",k,"=",str(v)[:120])
from collections import Counter
c=Counter()
for s in f["shapes"]:
    c[(s.get("kind"), tuple(sorted(s.keys())))]+=1
for k,n in c.most_common(8): print(n,k)
print("--- sample shapes ---")
for s in f["shapes"][:6]: print(s)
