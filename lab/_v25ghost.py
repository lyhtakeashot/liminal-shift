import json,sys
sys.stdout.reconfigure(encoding="utf-8")
P="data/frames.json"; d=json.load(open(P,encoding="utf-8")); S=32
# 除 a5 外，在 (135,50) 加一格「不可见实心」，与 a5 的黑格保持实心集合一致（防切换卡墙）
for fr in d["frames"]:
    if fr["id"]=="a5_2026": continue
    fr["shapes"]=[s for s in fr["shapes"] if s.get("note")!="v25 tunnel ghost"]
    fr["shapes"].append({"type":"polygon","points":[[135*S,50*S],[136*S,50*S],[136*S,51*S],[135*S,51*S]],
                         "solid":True,"color":"#00000000","note":"v25 tunnel ghost"})
json.dump(d,open(P,"w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
print("ghost added")
