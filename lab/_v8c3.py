import sys, json
sys.stdout.reconfigure(encoding="utf-8")
S=32
raw=open("data/frames.json",encoding="utf-8").read()
def poly(rows):
    pts=[]
    for gy,xl,xr in rows:
        pts.append(((xr+1)*S, gy*S)); pts.append(((xr+1)*S,(gy+1)*S))
    pts.append((rows[-1][1]*S,(rows[-1][0]+1)*S))
    for gy,xl,xr in reversed(rows):
        pts.append((xl*S,(gy+1)*S)); pts.append((xl*S,gy*S))
    out=[]
    for p in pts:
        if not out or out[-1]!=p: out.append(p)
    if out[0]==out[-1]: out.pop()
    return [list(p) for p in out]
arc=[]
for y0,y1,xl in [(60,66,121),(67,71,115),(72,76,109),(77,82,103),(83,85,97),(86,89,91)]:
    for gy in range(y0,y1+1): arc.append((gy,xl,134))
def fmt(pts,note):
    L=["        {",'          "points": [']
    for i,p in enumerate(pts): L.append("            [%d, %d]%s"%(p[0],p[1],"," if i<len(pts)-1 else ""))
    L+=["          ],",'          "solid": true,','          "label": "崖",','          "color": "#5d5346",','          "note": "%s"'%note,"        }"]
    return "\n".join(L)
new_txt=fmt(poly(arc),"v8c 东南角弧形加厚（内缘 gy60→89 逐段西推 121→91，避开玩具店院子 lot+2）")
n=0
while True:
    i=raw.find("东南角加厚")           # 旧 v8b 的标记（新块 note 是“弧形加厚”，不含这个词组? 含“角弧形加厚”）
    j=raw.find("东南角弧形加厚")
    if i>=0 and (j<0 or i<j):
        start=raw.rfind("\n        {",0,i); end=raw.find("\n        }",i)+len("\n        }")
        raw=raw[:start]+"\n"+new_txt+raw[end:]; n+=1
    else:
        break
json.loads(raw)
open("data/frames.json","w",encoding="utf-8",newline="\n").write(raw)
print("patched blocks:",n)
S2=32
for f in json.loads(raw)["frames"]:
    for s in f["shapes"]:
        if s.get("label")=="崖" and "东南" in (s.get("note") or ""):
            p=s["points"]; xs=[q[0] for q in p]; ys=[q[1] for q in p]
            print("  ",f["id"],"gx%d-%d gy%d-%d"%(min(xs)//S2,max(xs)//S2,min(ys)//S2,max(ys)//S2), s["note"][:12])
