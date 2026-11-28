import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/npc.json",encoding="utf-8"))
print(type(d), list(d)[:5] if isinstance(d,dict) else len(d))
print(json.dumps(d,ensure_ascii=False)[:800])
