import sys,json
sys.stdout.reconfigure(encoding="utf-8")
p="_ref/houses/houses_data.json"
raw=open(p,encoding="utf-8").read()
d=json.loads(raw)
out=json.dumps(d,ensure_ascii=False,indent=2)
print("roundtrip_equal:", out==raw, "len", len(out), len(raw))
out2=json.dumps(d,ensure_ascii=False,indent=2)+"\n"
print("with_newline_equal:", out2==raw)
