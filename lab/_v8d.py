import sys, json, math
sys.stdout.reconfigure(encoding="utf-8")
S=32
raw=open("data/frames.json",encoding="utf-8").read()

# 1/4 椭圆：圆心=地图右下角(150,112)，a=60 b=52；每行 1 格台阶 -> 地图尺度上读成弧
rows=[]
for gy in range(60, 90):
    t=(112-gy)/52.0
    if t>=1: xl=150
    else: xl=150-60*math.sqrt(max(0.0,1-t*t))
    x=int(round(xl))
    if gy<=82: x=max(x,99)      # 玩具店院子 lot+2 东界
    rows.append((gy,x,150))

def poly(rows):
    pts=[]
    for gy,xl,xr in rows:
        pts.append(((xr)*S, gy*S)); pts.append(((xr)*S,(gy+1)*S))
    pts.append((rows[-1][1]*S,(rows[-1][0]+1)*S))
    for gy,xl,xr in reversed(rows):
        pts.append((xl*S,(gy+1)*S)); pts.append((xl*S,gy*S))
    out=[]
    for p in pts:
        if not out or out[-1]!=p: out.append(p)
    if out[0]==out[-1]: out.pop()
    return [list(p) for p in out]

def fmt(pts,note):
    L=["        {",'          "points": [']
    for i,p in enumerate(pts): L.append("            [%d, %d]%s"%(p[0],p[1],"," if i<len(pts)-1 else ""))
    L+=["          ],",'          "solid": true,','          "label": "崖",','          "color": "#5d5346",','          "note": "%s"'%note,"        }"]
    return "\n".join(L)

new_txt=fmt(poly(rows),"v8d 东南角 1/4 椭圆弧形（圆心右下角 a=60 b=52，逐行 1 格台阶，内缘 gy60 x150 → gy89 x91）")
n=0
while True:
    i=raw.find("东南角")
    hits=[k for k in ("v8c 东南角弧形加厚","v8b 东南角加厚","v8c 东南角加厚") if k in raw]
    if not hits: break
    k=raw.find(hits[0]) if False else min(raw.find(h) for h in hits if raw.find(h)>=0)
    start=raw.rfind("\n        {",0,k); end=raw.find("\n        }",k)+len("\n        }")
    raw=raw[:start]+"\n"+new_txt+raw[end:]; n+=1
json.loads(raw)
open("data/frames.json","w",encoding="utf-8",newline="\n").write(raw)
print("patched",n)
for f in json.loads(raw)["frames"]:
    for s in f["shapes"]:
        if s.get("label")=="崖" and "东南" in (s.get("note") or ""):
            p=s["points"]; xs=[q[0] for q in p]; ys=[q[1] for q in p]
            print("  ",f["id"],"gx%d-%d gy%d-%d pts=%d"%(min(xs)//S,max(xs)//S,min(ys)//S,max(ys)//S,len(p)),s["note"][:10])
print("rows:",[(gy,x) for gy,x,_ in rows][::4])
