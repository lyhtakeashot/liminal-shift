import json,sys
sys.stdout.reconfigure(encoding="utf-8")
p="data/frames.json"; S=32
d=json.load(open(p,encoding="utf-8"))
plan={"a1_1926":(13,97),"a2_1951":(25,91)}
for fr in d["frames"]:
    if fr["id"] not in plan: continue
    lo,hi=plan[fr["id"]]
    keep=[];cut=0
    for s in fr["shapes"]:
        if "路" in str(s.get("label","")) and s.get("type")=="rect":
            x0=s["rect"][0]//S
            if x0<lo or x0>hi: cut+=1; continue
        keep.append(s)
    fr["shapes"]=keep
    print(fr["id"],"保留主路",lo,"..",hi,"，删除路面块",cut)
json.dump(d,open(p,"w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
