import json,sys
sys.stdout.reconfigure(encoding="utf-8")
p="data/frames.json"; S=32
d=json.load(open(p,encoding="utf-8"))
# a3：第一个分支 25 → 左端 22；最后一个分支 106 → 右端 108
lo,hi=22,108
for fr in d["frames"]:
    if fr["id"]!="a3_1976": continue
    keep=[];cut=0
    for s in fr["shapes"]:
        if "路" in str(s.get("label","")) and s.get("type")=="rect":
            x0=s["rect"][0]//S
            if x0<lo or x0>hi: cut+=1; continue
        keep.append(s)
    fr["shapes"]=keep
    print("a3 保留主路",lo,"..",hi,"，删除",cut,"块")
json.dump(d,open(p,"w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
