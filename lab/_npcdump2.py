import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/npc.json",encoding="utf-8"))
for e in d["npcs"]:
    print(e["frame"], e["id"], e["pos"], e["facing"])
