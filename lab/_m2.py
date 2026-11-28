import json,io
p="_ref/art/_assets_a1a3/_a1a3_assets.json"
d=json.load(io.open(p,encoding="utf-8"))
print("keys=",list(d.keys()))
pr=d.get("props",[])
print("props=",len(pr))
shorts=sorted({str(x.get("short",x.get("name",""))) for x in pr})
print("shorts=",len(shorts))
print(shorts[:40])
