import sys, json
sys.stdout.reconfigure(encoding="utf-8")
p="_ref/houses/houses_data.json"
s=open(p,encoding="utf-8").read()
i=s.find('"shen_a5"')
assert i>0
j=s.find('"id"', i+12)
if j<0: j=len(s)
blk=s[i:j]
pairs=[("        10,\n        16\n","        10,\n        17\n"),
       ("        10,\n        20\n","        10,\n        21\n"),
       ("        10,\n        24\n","        10,\n        25\n")]
for old,new in pairs:
    assert blk.count(old)==1, (old, blk.count(old))
    blk=blk.replace(old,new)
s=s[:i]+blk+s[j:]
open(p,"w",encoding="utf-8",newline="").write(s)
d=json.loads(s); hs={h["id"]:h for h in d}
print("a5 doors =", hs["shen_a5"]["doors"])
print("a4 doors =", hs["shen_a4"]["doors"])
