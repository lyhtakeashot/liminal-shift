import sys,json,math
sys.stdout.reconfigure(encoding="utf-8")
p="data/frames.json"
raw=open(p,encoding="utf-8").read()
S=32.0; W=4800.0
R=16.0
# 东南：北边缘 gy=90 处起弧；东带 x>=136
def se_xl(gy):
    d=90-gy
    if d<=0: return 136.0
    if d>=R: return 136.0
    return 136.0+math.sqrt(R*R-d*d)
# 西南：西带 x<=12，弧向内收
def sw_xr(gy):
    d=90-gy
    if d<=0: return 12.0
    if d>=R: return 12.0
    return 12.0-math.sqrt(R*R-d*d)

def poly_se():
    gy0=90-int(R)   # 74
    rows=[(gy,min(150.0,se_xl(gy))) for gy in range(gy0,90)]
    pts=[(int(round(rows[0][1]*S)),int(gy0*S)),(int(W),int(gy0*S)),(int(W),90*S),(136*32,90*32)]
    for gy,x in reversed(rows):
        pts.append((int(round(x*S)),int((gy+1)*S)))
        pts.append((int(round(x*S)),int(gy*S)))
    return pts
def poly_sw():
    gy0=90-int(R)
    rows=[(gy,max(0.0,sw_xr(gy))) for gy in range(gy0,90)]
    pts=[(int(round(rows[0][1]*S)),int(gy0*S)),(0,int(gy0*S)),(0,90*S),(13*32,90*32)]
    for gy,x in reversed(rows):
        pts.append((int(round(x*S)),int((gy+1)*S)))
        pts.append((int(round(x*S)),int(gy*S)))
    return pts

def fmt(pts,note):
    body=",\n".join('            [%d, %d]'%(a,b) for a,b in pts)
    return ('        {\n          "type": "polygon",\n          "points": [\n'+body+
            '\n          ],\n          "solid": true,\n          "label": "崖",\n'
            '          "color": "#5d5346",\n          "note": "%s"\n        }'%note)

new_se=fmt(poly_se(),"v9 东南角凹弧（内缘从东带 x136 起，向场内凹进 R16）")
new_sw=fmt(poly_sw(),"v9 西南角凹弧（内缘从西带 x12 起，向场内凹进 R16）")
n=0
def repl(block):
    global n
    if "v8b 西南角加厚" in block: n+=1; return new_sw
    if "v8e 东南角" in block: n+=1; return new_se
    return block
res=[];idx=0
while True:
    i=raw.find("\n        {",idx)
    if i<0: res.append(raw[idx:]);break
    j=raw.find("\n        }",i)
    res.append(raw[idx:i]);res.append(repl(raw[i:j+len("\n        }")]))
    idx=j+len("\n        }")
raw="".join(res)
json.loads(raw)
open(p,"w",encoding="utf-8",newline="\n").write(raw)
print("replaced",n,"se_pts",len(poly_se()),"sw_pts",len(poly_sw()))
