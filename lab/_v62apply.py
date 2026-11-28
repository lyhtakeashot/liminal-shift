import json,sys
sys.stdout.reconfigure(encoding="utf-8")
polys=json.load(open("lab/_v62_polys.json",encoding="utf-8"))
p="data/frames.json"
d=json.load(open(p,encoding="utf-8"))
for fr in d["frames"]:
    keep=[s for s in fr["shapes"] if s.get("label") not in ("崖","隧道")]
    fr["shapes"]=keep+[json.loads(json.dumps(x)) for x in polys]
json.dump(d,open(p,"w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
print("已写入 v62（%d 点多边形，五帧一致）"%len(polys[0]["points"]))
