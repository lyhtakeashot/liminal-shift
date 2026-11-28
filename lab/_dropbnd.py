import json,sys
sys.stdout.reconfigure(encoding="utf-8")
p="_ref/houses/houses_data.json"
d=json.load(open(p,encoding="utf-8"))
n=len(d)
d=[h for h in d if not str(h.get("id","")).startswith("bnd_")]
json.dump(d,open(p,"w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
print("houses:",n,"->",len(d))
