import json,sys
sys.stdout.reconfigure(encoding="utf-8")

# ---- 1) houses_data: 打开两个 clue，挪一格水泥封层 ----
p="_ref/houses/houses_data.json"
raw=open(p,encoding="utf-8").read()
d=json.loads(raw)
n=0
for h in d:
    if h.get("id")=="school":
        for fu in h.get("furniture",[]):
            if fu.get("name")=="捐建牌匾" and not fu.get("clue"):
                fu["clue"]=True; n+=1
    if h.get("id")=="mill_a3":
        for fu in h.get("furniture",[]):
            if fu.get("name")=="木跳板+记码牌" and not fu.get("clue"):
                fu["clue"]=True; n+=1
            if fu.get("name")=="水泥封层" and fu.get("rect")==[8,12,1,1]:
                fu["rect"]=[9,12,1,1]; n+=1
open(p,"w",encoding="utf-8",newline="\n").write(json.dumps(d,ensure_ascii=False,indent=2))
print("houses_data patched:",n)

# ---- 2) frames.json: a5 增加校史室旧账检视点；a2 账桌/老井、a3 水泥封层补句 ----
p="data/frames.json"
d=json.load(open(p,encoding="utf-8"))
for fr in d["frames"]:
    if fr["id"]=="a5_2026":
        hs=fr.setdefault("hotspots",[])
        if not any(h.get("diary")=="zhou_ledger" for h in hs):
            hs.append({
                "pos":[1200,2320],
                "title":"校史室 · 旧账册",
                "reach":88,
                "text":"校史室门口摆着一只掉漆木箱，里头压着一本旧账。纸边一碰就碎。",
                "diary":"zhou_ledger",
            })
            print("a5 hotspot added")
json.dump(d,open(p,"w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
print("frames patched")
