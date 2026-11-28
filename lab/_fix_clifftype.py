import json,sys
sys.stdout.reconfigure(encoding="utf-8")
p="data/frames.json"
d=json.load(open(p,encoding="utf-8"))
n=0
for fr in d["frames"]:
    for s in fr["shapes"]:
        if s.get("label")=="崖" and not s.get("type"):
            s["type"]="polygon"; n+=1
json.dump(d,open(p,"w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
print("补 type=polygon 的崖块数:",n)
