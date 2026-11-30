import json,sys,subprocess,os
sys.stdout.reconfigure(encoding="utf-8")
# 用 godot 探针的输出已经算过一次；这里按房屋统计，靠 prop_match 的同一份 manifest 近似：
# 直接读 manifest 的 short 名单，与家具名做包含/同义匹配，给出"可能可复用"的估计。
m=json.load(open("_ref/art/_assets_a1a3/_a1a3_assets.json",encoding="utf-8"))
shorts=sorted({p.get("short","") for p in m.get("props",[])})
print("manifest shorts(%d): %s"%(len(shorts)," ".join(shorts[:40])))
d=json.load(open("_ref/houses/houses_data.json",encoding="utf-8"))
# 只看玩家真会进去的 5 栋：每帧的主角房
import collections
for h in d:
    fu=h.get("furniture",[])
    if not fu: continue
    print("  %-12s %3d 件  名字样例: %s"%(h["id"],len(fu),",".join(f.get("name","") for f in fu[:6])))
