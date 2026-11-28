import json,sys
sys.stdout.reconfigure(encoding="utf-8")
p="data/frames.json"; S=32
d=json.load(open(p,encoding="utf-8"))
def rect(x0,y0,x1,y1,note):
    return {"type":"polygon","label":"隧道","solid":True,"color":"#000000","note":note,
            "points":[[x0*S,y0*S],[x1*S,y0*S],[x1*S,y1*S],[x0*S,y1*S]]}
for fr in d["frames"]:
    fr["shapes"]=[s for s in fr["shapes"] if s.get("label")!="隧道"]
    fr["shapes"].append(rect(136,50,137,54,"v64 隧道口·东"))
    fr["shapes"].append(rect(9,50,10,54,"v64 隧道口·西"))
json.dump(d,open(p,"w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
print("东黑格 gx136 / 西黑格 gx9，行 50..53，五帧一致")
