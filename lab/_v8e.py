import sys, json, math
sys.stdout.reconfigure(encoding="utf-8")
S=32; W=4800
raw=open("data/frames.json",encoding="utf-8").read()
# 内缘：逐行 xl
rows=[]
for gy in range(60,90):
    t=(112-gy)/52.0
    xl = 150 if t>=1 else 150-60*math.sqrt(max(0.0,1-t*t))
    x=int(round(xl))
    if gy<=82: x=max(x,99)
    rows.append((gy,x))
# 只保留 xl 变化的行，避免共线点
pts=[]
prev=None
for gy,x in rows:
    pts.append((gy,x))
out=[]
for i,(gy,x) in enumerate(pts):
    if prev is None or x!=prev:
        out.append((gy,x)); prev=x
# 构造多边形：上边 -> 右边缘一条直边 -> 下边 -> 左侧台阶回溯
poly=[]
gy0,x0=rows[0]; gy1,x1=rows[-1]
poly.append((x0*S, gy0*S))
poly.append((W, gy0*S))
poly.append((W, (gy1+1)*S))
poly.append((x1*S, (gy1+1)*S))
# 左侧台阶从下往上
steps=[]
prevx=None
for gy,x in rows:
    if prevx is None or x!=prevx: steps.append((gy,x)); prevx=x
for gy,x in reversed(steps):
    poly.append((x*S,(gy+1)*S))
    poly.append((x*S,gy*S))
# 去重
clean=[]
for p in poly:
    if not clean or clean[-1]!=p: clean.append(p)
if clean[0]==clean[-1]: clean.pop()

def fmt(p,note):
    L=["        {",'          "points": [']
    for i,q in enumerate(p): L.append("            [%d, %d]%s"%(q[0],q[1],"," if i<len(p)-1 else ""))
    L+=["          ],",'          "solid": true,','          "label": "崖",','          "color": "#5d5346",','          "note": "%s"'%note,"        }"]
    return "\n".join(L)

new_txt=fmt(clean,"v8e 东南角四分一椭圆弧（内缘逐行 1 格台阶，右边缘单点收敛，避免共线点导致三角化失败）")
n=0
while "v8d 东南角" in raw:
    i=raw.find("v8d 东南角"); start=raw.rfind("\n        {",0,i); end=raw.find("\n        }",i)+len("\n        }")
    raw=raw[:start]+"\n"+new_txt+raw[end:]; n+=1
json.loads(raw)
open("data/frames.json","w",encoding="utf-8",newline="\n").write(raw)
print("patched",n,"points",len(clean))
print("left edge steps:",steps)
