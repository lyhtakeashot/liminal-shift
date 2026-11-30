import os,re,sys,json
sys.stdout.reconfigure(encoding="utf-8")
root="."
refs=set()
for dirpath,_,files in os.walk("scripts"):
    for fn in files:
        if not fn.endswith(".gd"): continue
        s=open(os.path.join(dirpath,fn),encoding="utf-8",errors="ignore").read()
        for m in re.finditer(r'res://(assets/[\w/\-\.]+\.(?:png|wav|ttf|tres))', s):
            refs.add(m.group(1))
for fn in ("data/frames.json","data/npc.json","_ref/houses/houses_data.json"):
    s=open(fn,encoding="utf-8",errors="ignore").read()
    for m in re.finditer(r'(assets/[\w/\-\.]+\.(?:png|wav))', s):
        refs.add(m.group(1))
missing=[r for r in sorted(refs) if not os.path.exists(r)]
print("代码/数据引用资源:",len(refs),"  缺失:",len(missing))
for r in missing: print("   MISSING",r)
# 美术资产未使用统计
src=0; unused=[]
for dirpath,_,files in os.walk("美术资产"):
    for fn in files:
        if fn.lower().endswith((".png",".jpg")): src+=1
print("美术资产 源图:",src,"张")
# 关键美术清单
for d in ("assets/npc","assets/village/scene","assets/fonts","assets/art","assets/audio","assets/audio/voice"):
    if os.path.isdir(d):
        pngs=[f for f in os.listdir(d) if f.lower().endswith((".png",".wav",".ttf",".tres"))]
        print(f"  {d}: {len(pngs)} 个")
