import json,sys,io
sys.stdout.reconfigure(encoding="utf-8")
p="data/npc.json"
raw=open(p,encoding="utf-8").read()
d=json.loads(raw)
round1=json.dumps(d,ensure_ascii=False,indent=2)
print("roundtrip_same",round1==raw, "len",len(raw))
for e in d["npcs"]:
    if e["frame"]=="a5_2026":
        if e["id"]=="m3": e["pos"]=[2208,1600]; e["facing"]="right"
        if e["id"]=="w3": e["pos"]=[2528,1728]; e["facing"]="left"
out=json.dumps(d,ensure_ascii=False,indent=2)+("\n" if raw.endswith("\n") else "")
open(p,"w",encoding="utf-8",newline="").write(out)
print("written")
