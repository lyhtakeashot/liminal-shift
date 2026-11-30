import json,sys
sys.stdout.reconfigure(encoding="utf-8")
m=json.load(open("_ref/art/_assets_a1a3/_a1a3_assets.json",encoding="utf-8"))
print("keys:",list(m.keys()))
p=m["props"][0]
print("sample:",json.dumps(p,ensure_ascii=False))
print("shorts:",len({x["short"] for x in m["props"]}))
