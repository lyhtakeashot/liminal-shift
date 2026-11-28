import json,sys
sys.stdout.reconfigure(encoding="utf-8")
p="data/frames.json"
d=json.load(open(p,encoding="utf-8"))
S=32
def rect(x0,y0,x1,y1,note):
    return {"type":"polygon","label":"隧道","solid":True,"color":"#000000","note":note,
            "points":[[x0*S,y0*S],[x1*S,y0*S],[x1*S,y1*S],[x0*S,y1*S]]}
for fr in d["frames"]:
    fr["shapes"]=[s for s in fr["shapes"] if s.get("label")!="隧道"]
    # 东洞口：岩体第一格 gx136，行 gy50..53
    fr["shapes"].append(rect(136,50,137,54,"v63 隧道口·东"))
    # 西洞口：岩体最后一格 gx8，行 gy50..53（镜像）
    fr["shapes"].append(rect(8,50,9,54,"v63 隧道口·西"))
json.dump(d,open(p,"w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
print("东洞口 gx136 / 西洞口 gx8，各 1 格深 × 4 行，五帧一致")
