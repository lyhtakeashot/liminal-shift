import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/npc.json",encoding="utf-8"))
print(json.dumps(d,ensure_ascii=False)[:400])
