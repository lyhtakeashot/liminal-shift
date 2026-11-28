import json,sys,subprocess
sys.stdout.reconfigure(encoding="utf-8")
def load(rev):
    return json.loads(subprocess.run(["git","show",rev+":data/frames.json"],capture_output=True,text=True,encoding="utf-8").stdout)
def cliffs(d):
    return {fr["id"]:[[tuple(p) for p in s["points"]] for s in fr["shapes"] if s.get("label")=="崖"] for fr in d["frames"]}
base=cliffs(load("e4202ea")); now=cliffs(json.load(open("data/frames.json",encoding="utf-8")))
same=all(base[k]==now[k] for k in base)
print("定稿 e4202ea 与 现在：崖体完全一致 =", same)
# 打印右下弧逐行左缘（曲率特征），证明是弧不是直角
fr=[f for f in json.load(open("data/frames.json",encoding="utf-8"))["frames"] if f["id"]=="a5_2026"][0]
se=[s for s in fr["shapes"] if s.get("label")=="崖" and len(s["points"])==88][0]
pts=[(p[0]/32.0,p[1]/32.0) for p in se["points"]]
rows={}
for i in range(len(pts)):
    x1,y1=pts[i];x2,y2=pts[(i+1)%len(pts)]
    if abs(y1-y2)>0.5: continue
    gy=int(round(min(y1,y2)))
    rows.setdefault(gy,[]).append(min(x1,x2))
out=[(gy,int(min(v))) for gy,v in sorted(rows.items()) if gy%4==0]
print("东南弧左缘取样 gy:gx =", " ".join("%d:%d"%t for t in out))
