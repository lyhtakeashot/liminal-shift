import sys,json
sys.stdout.reconfigure(encoding="utf-8")
man=json.load(open("_ref/art/_assets_extra/props_extra.json",encoding="utf-8"))
print("type", type(man), "keys", list(man)[:6] if isinstance(man,dict) else len(man))
if isinstance(man,dict):
    for k in list(man)[:3]:
        print(k, "->", str(man[k])[:200])
