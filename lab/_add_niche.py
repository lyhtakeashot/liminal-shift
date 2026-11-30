import json,sys,copy
sys.stdout.reconfigure(encoding="utf-8")
p="_ref/art/_assets_extra/props_extra.json"
raw=open(p,encoding="utf-8").read()
d=json.loads(raw)
before=len(d["props"])
if any(x.get("id")=="niche_1x4" for x in d["props"]):
    print("ALREADY_PRESENT"); sys.exit(0)
d["props"].append({
 "id": "niche_1x4",
 "name": "墙基暗龛",
 "short": "暗龛",
 "w": 1,
 "h": 4,
 "px": [32, 128],
 "layer": "props",
 "zone": "house",
 "yard_building": False,
 "uses": 1,
 "houses": ["mill_a2", "mill_a3"],
 "clue_houses": [],
 "path": "assets/village/props2/niche_1x4.png",
 "notes": ["lead 补：暗龛原本没有贴图、退回纯色，敞开后是一块死黑，像墙上开了个洞；改成挖进去的龛腔 + 底部石台 + 台上的《水簿》油布包"],
 "code": "F145"
})
out=json.dumps(d,ensure_ascii=False,indent=1)
open(p,"w",encoding="utf-8",newline="\n").write(out+"\n")
print("APPENDED", before, "->", len(d["props"]))
