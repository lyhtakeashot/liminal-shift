import json, sys
sys.stdout.reconfigure(encoding="utf-8")
p="data/frames.json"
raw=open(p,"rb").read()
d=json.loads(raw.decode("utf-8"))
for kw in [dict(ensure_ascii=False,indent=2),dict(ensure_ascii=False,indent=2,separators=(",",": "))]:
    s=json.dumps(d,**kw)
    print(kw, len(s.encode()), len(raw), s.encode()==raw, (s+"\n").encode()==raw)
