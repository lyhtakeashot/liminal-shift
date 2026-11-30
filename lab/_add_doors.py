import sys, json
sys.stdout.reconfigure(encoding="utf-8")
p="_ref/houses/houses_data.json"
s=open(p,encoding="utf-8").read()
old = '"doors": [\n      [\n        26,\n        24\n      ]\n    ],\n    "gate": [\n      [\n        29,\n        33\n      ]\n    ],'
new_doors = [[26,24],[10,12],[15,10],[21,10],[26,12],[10,16],[10,20],[10,24],[14,26]]
block = '"doors": [\n' + ",\n".join("      [\n        %d,\n        %d\n      ]" % (a,b) for a,b in new_doors) + '\n    ],\n    "gate": [\n      [\n        29,\n        33\n      ]\n    ],'
assert s.count(old) == 1, ("count", s.count(old))
s = s.replace(old, block)
open(p,"w",encoding="utf-8",newline="").write(s)
d = json.loads(s)
hs = {h["id"]: h for h in d}
print("shen_a5 doors =", hs["shen_a5"]["doors"])
print("gate =", hs["shen_a5"]["gate"])
print("json_ok houses =", len(hs))
