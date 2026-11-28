import io,re
p=r"data\frames.json"
lines=open(p,encoding="utf-8").read().split("\n")
print("total lines",len(lines))
for i,l in enumerate(lines):
    if '"type": "house"' in l or '"house"' in l or "院墙" in l or "院门" in l or "empty_e" in l:
        print(i+1,"|",l.strip()[:200])
