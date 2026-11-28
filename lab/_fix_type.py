import sys,json,re
sys.stdout.reconfigure(encoding="utf-8")
p="data/frames.json"
raw=open(p,encoding="utf-8").read()
d=json.loads(raw)
fixed=0
for fr in d["frames"]:
    for s in fr["shapes"]:
        if "points" in s and "type" not in s:
            s["type"]="polygon"; fixed+=1
if fixed:
    # 用文本级插入，保持原格式（短数组行内）
    for fr in d["frames"]:
        pass
json.dump(d,open(p,"w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
print("fixed",fixed)
d2=json.load(open(p,encoding="utf-8"))
fr=[f for f in d2["frames"] if f["id"]=="a5_2026"][0]
for i,s in enumerate(fr["shapes"]):
    if s.get("label")=="崖": print(i,sorted(s.keys()),len(s["points"]))
