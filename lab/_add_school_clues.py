import json,sys
sys.stdout.reconfigure(encoding="utf-8")
p="_ref/houses/houses_data.json"
d=json.load(open(p,encoding="utf-8"))
h=[x for x in d if x["id"]=="school"][0]
for it in h["furniture"]:
    if it["name"] in {"公告板","旧挂钟","荣誉榜","课程表"}:
        it.pop("clue",None)
want={"公告板":1,"旧挂钟":1,"荣誉榜":2,"课程表":1}   # 每个最多置几个
got={}
n=0
for it in h["furniture"]:
    nm=it["name"]
    if nm in want and got.get(nm,0)<want[nm]:
        it["clue"]=True; got[nm]=got.get(nm,0)+1; n+=1
print("clue set:", n, got)
open(p,"w",encoding="utf-8",newline="").write(json.dumps(d,ensure_ascii=False,indent=2))
print("clue total in school:", sum(1 for x in h["furniture"] if x.get("clue")))
