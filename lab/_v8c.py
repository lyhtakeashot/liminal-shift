import sys, json, re
sys.stdout.reconfigure(encoding="utf-8")
S=32
raw=open("data/frames.json",encoding="utf-8").read()

# ---------- 1) 删掉 v8 的边界装饰房（bnd_a/bnd_b/bnd_c × 5 帧） ----------
def remove_obj(text, key):
    """删掉 shapes 数组里含 key 的对象（8 空格缩进顶层对象）"""
    i=text.find(key)
    if i<0: return text, False
    start=text.rfind("\n        {", 0, i)
    end=text.find("\n        }", i)
    if start<0 or end<0: return text, False
    end+=len("\n        }")
    # 处理逗号
    before=text[:start]; after=text[end:]
    if after.lstrip().startswith(","): after="\n"+after.lstrip()[1:].lstrip("\n")
    elif before.rstrip().endswith(","): before=before.rstrip()[:-1]+"\n"
    return before+after, True

total=0
for n in ("a1","a2","a3","a4","a5"):
    for c in "abc":
        for _ in range(1):
            raw,ok=remove_obj(raw,'"id": "bnd_%s%s"'%(c,n[1]))
            total+=1 if ok else 0
print("removed house objs:",total)
json.loads(raw)

# ---------- 2) 东南角改成弧形加厚 ----------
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
segs=[(60,66,121),(67,71,115),(72,76,109),(77,81,103),(82,85,97),(86,89,91)]
for y0,y1,xl in segs:
    for gy in range(y0,y1+1): arc.append((gy,xl,134))

def fmt(pts,note):
    L=["        {",'          "points": [']
    for i,p in enumerate(pts): L.append("            [%d, %d]%s"%(p[0],p[1],"," if i<len(pts)-1 else ""))
    L+=["          ],",'          "solid": true,','          "label": "崖",','          "color": "#5d5346",','          "note": "%s"'%note,"        }"]
    return "\n".join(L)

new_txt = fmt(poly(arc),"v8c 东南角弧形加厚（内缘 gy60→89 逐段西推 121→91，避开玩具店院子 lot+2）")
# 替换旧 SE 块
i=raw.find("v8b 东南角加厚")
start=raw.rfind("\n        {", 0, i); end=raw.find("\n        }", i)+len("\n        }")
raw=raw[:start]+"\n"+new_txt+raw[end:]
json.loads(raw)
open("data/frames.json","w",encoding="utf-8",newline="\n").write(raw)
d=json.loads(raw)
for f in d["frames"]:
    cl=[s for s in f["shapes"] if s.get("label")=="崖"]
    hs=[s for s in f["shapes"] if s.get("type")=="house"]
    print(f["id"],"崖",len(cl),"house",len(hs))
