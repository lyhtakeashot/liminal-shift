import sys,json
sys.stdout.reconfigure(encoding="utf-8")
S=32
def poly(rows):
    """rows: list of (gy, xl, xr) 行区间 -> 阶梯多边形(像素)"""
    pts=[]
    for gy,xl,xr in rows:
        pts.append(((xr+1)*S, gy*S)); pts.append(((xr+1)*S,(gy+1)*S))
    gy_last=rows[-1][0]
    pts.append((rows[-1][1]*S,(gy_last+1)*S))
    for gy,xl,xr in reversed(rows):
        pts.append((xl*S,(gy+1)*S)); pts.append((xl*S,gy*S))
    out=[]
    for p in pts:
        if not out or out[-1]!=p: out.append(p)
    if out[0]==out[-1]: out.pop()
    return [list(p) for p in out]

# 西南角：左边界固定 gx13，右边界从 18 逐行长到 26
sw=[]
for k,gy in enumerate(range(76,90)):
    xr=min(26,18+k)
    sw.append((gy,13,xr))
# 右下角：右边界固定 gx134，左边界从 121 逐行缩到 99
se=[]
for k,gy in enumerate(range(76,90)):
    xl=max(99,121-k*2)
    se.append((gy,xl,134))

def fmt(pts,note):
    L=[]
    L.append("        {")
    L.append('          "points": [')
    for i,p in enumerate(pts):
        L.append("            [%d, %d]%s"%(p[0],p[1],"," if i<len(pts)-1 else ""))
    L.append("          ],")
    L.append('          "solid": true,')
    L.append('          "label": "崖",')
    L.append('          "color": "#5d5346",')
    L.append('          "note": "%s"'%note)
    L.append("        }")
    return "\n".join(L)

blk = "        },\n" + fmt(poly(sw),"v8b 西南角加厚（西 13..26 / 南 76..89，避开周家与学校院子 lot+2）") + ",\n" + fmt(poly(se),"v8b 东南角加厚（东 99..134 / 南 76..89，避开郑家与玩具店院子 lot+2）") + "\n      ],\n      \"hotspots\""
old = "        }\n      ],\n      \"hotspots\""
raw=open("data/frames.json",encoding="utf-8").read()
n=raw.count(old)
print("occurrences:",n)
if n!=5: raise SystemExit("expected 5 frames")
raw2=raw.replace(old,blk)
json.loads(raw2)  # 语法自检
open("data/frames.json","w",encoding="utf-8",newline="\n").write(raw2)
d=json.loads(raw2)
for f in d["frames"]:
    cl=[s for s in f["shapes"] if s.get("label")=="崖"]
    print(f["id"],"崖",len(cl))
