import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("_ref/art/_assets_extra/props_extra.json",encoding="utf-8"))
print("keys:", list(d.keys()))
for k,v in d.items():
    if isinstance(v,list):
        print(k,"len",len(v),"first",json.dumps(v[0],ensure_ascii=False)[:300])
    elif isinstance(v,dict):
        print(k,"dict len",len(v))
        it=list(v.items())[:3]
        for a,b in it: print("  ",a,json.dumps(b,ensure_ascii=False)[:200])
