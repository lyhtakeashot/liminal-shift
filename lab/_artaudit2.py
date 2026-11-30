import json,re,sys,os
sys.stdout.reconfigure(encoding="utf-8")
# 家具名全集
d=json.load(open("_ref/houses/houses_data.json",encoding="utf-8"))
names=set()
for h in d:
    for fu in h.get("furniture",[]):
        names.add(fu.get("name",""))
print("家具条目:",sum(len(h.get('furniture',[])) for h in d),"  不同名字:",len(names))
# 贴图映射表在哪
s=open("scripts/asset_draw.gd",encoding="utf-8").read()
print("asset_draw 行数:",s.count("\n"))
for pat in ("FURNITURE","PROP","MANIFEST","short"): 
    print("  含",pat,":",s.count(pat))
m=json.load(open("_ref/art/_assets_a1a3/_a1a3_assets.json",encoding="utf-8")) if os.path.exists("_ref/art/_assets_a1a3/_a1a3_assets.json") else None
if m: print("manifest props:",len(m.get("props",[])))
mapped=set(re.findall(r'"([^"]+)":\s*\[', s))
hit=[n for n in names if n in s]
print("名字直接在 asset_draw 源码里出现:",len(hit),"/",len(names))
miss=sorted(names-set(hit))
print("源码里没出现的名字(前25):",miss[:25])
