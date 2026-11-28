import sys,json,re,math
sys.stdout.reconfigure(encoding="utf-8")
p="data/frames.json"
raw=open(p,encoding="utf-8").read()

S=32; W=4800
rows=[]
for gy in range(60,90):
    t=(112-gy)/52.0
    xl = 150 if t>=1 else 150-60*math.sqrt(max(0.0,1-t*t))
    x=int(round(xl))
    if gy<=82: x=max(x,99)
    rows.append((gy,x))
steps=[]; prevx=None
for gy,x in rows:
    if prevx is None or x!=prevx: steps.append((gy,x)); prevx=x
gy0,x0=rows[0]; gy1,x1=rows[-1]
poly=[(x0*S,gy0*S),(W,gy0*S),(W,(gy1+1)*S),(x1*S,(gy1+1)*S)]
for gy,x in reversed(steps):
    poly.append((x*S,(gy+1)*S)); poly.append((x*S,gy*S))
clean=[]
for q in poly:
    if not clean or clean[-1]!=q: clean.append(q)
if clean[0]==clean[-1]: clean.pop()
pts=",\n".join('            [%d, %d]'%(a,b) for a,b in clean)
newtxt=("        {\n          \"type\": \"polygon\",\n          \"points\": [\n"+pts+
        "\n          ],\n          \"solid\": true,\n          \"label\": \"崖\",\n"
        "          \"color\": \"#5d5346\",\n"
        "          \"note\": \"v8e 东南角四分一椭圆弧（内缘逐行 1 格台阶，右边缘单点收敛）\"\n        }")

# 1) 换掉 v8d 弧
n1=0
while "v8d 东南角" in raw:
    i=raw.find("v8d 东南角"); st=raw.rfind("\n        {",0,i); en=raw.find("\n        }",i)+len("\n        }")
    raw=raw[:st]+"\n"+newtxt+raw[en:]; n1+=1

# 2) 给所有含 崖 的块补 type
blocks=[]
out=[]; pos=0
def add_type(block):
    if '"label": "崖"' in block and '"type"' not in block:
        return block.replace("{", "{\n          \"type\": \"polygon\",", 1)
    return block
res=[]
idx=0
while True:
    i=raw.find("\n        {",idx)
    if i<0: res.append(raw[idx:]); break
    j=raw.find("\n        }",i)
    res.append(raw[idx:i]); res.append(add_type(raw[i:j+len("\n        }")]))
    idx=j+len("\n        }")
raw="".join(res)
json.loads(raw)
open(p,"w",encoding="utf-8",newline="\n").write(raw)
d=json.load(open(p,encoding="utf-8"))
fr=[f for f in d["frames"] if f["id"]=="a5_2026"][0]
for i,s in enumerate(fr["shapes"]):
    if s.get("label")=="崖": print(i,sorted(s.keys()),len(s["points"]))
print("arc_replaced",n1)
