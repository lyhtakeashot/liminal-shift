import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
fs=d["frames"] if isinstance(d,dict) else d
print(len(fs))
for f in fs:
    print({k:v for k,v in f.items() if k in ("id","year","title","name","label","caption","place","subtitle")})
