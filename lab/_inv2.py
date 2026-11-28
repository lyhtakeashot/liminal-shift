import json,io,sys
sys.stdout.reconfigure(encoding="utf-8")
fr=json.load(io.open("data/frames.json",encoding="utf-8"))
f=fr["frames"][0]
print("frame keys:", list(f.keys()))
for k,v in f.items():
    if isinstance(v,list):
        print(k,"len",len(v))
        if v and isinstance(v[0],dict):
            print("   sample0:", json.dumps(v[0],ensure_ascii=False)[:300])
