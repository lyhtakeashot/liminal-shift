import json,sys
sys.stdout.reconfigure(encoding="utf-8")
p="data/frames.json"; S=32
d=json.load(open(p,encoding="utf-8"))
for fr in d["frames"]:
    if fr["id"] in ("a4_2001","a5_2026"): continue
    before=len(fr["shapes"])
    keep=[]
    for s in fr["shapes"]:
        lab=str(s.get("label",""))
        if "路" in lab and s.get("type")=="rect":
            r=s["rect"]
            if r[0]//S >= 84: continue      # 洞口不存在 ⇒ 东段路到岔口为止
        keep.append(s)
    fr["shapes"]=keep
    print(fr["id"],"删除路面块:",before-len(keep))
json.dump(d,open(p,"w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
