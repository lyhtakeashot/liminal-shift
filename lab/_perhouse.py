import sys,json
from collections import Counter, defaultdict
sys.stdout.reconfigure(encoding="utf-8")
hs=json.load(open("_ref/houses/houses_data.json",encoding="utf-8"))
fr=json.load(open("data/frames.json",encoding="utf-8"))
# 每帧哪些房子出现
per=defaultdict(list)
for f in fr["frames"]:
    for s in f["shapes"]:
        if s.get("type")=="house":
            per[s["id"]].append(f["id"])
print("房屋 → 出现帧 / clue 家具数 / 房间数")
tot_clue=0
for h in hs:
    clue=sum(1 for x in h["furniture"] if x.get("clue"))
    tot_clue+=clue
    print(f"  {h['id']:10s} frames={','.join(per.get(h['id'],[])) or '-':28s} clue={clue:2d} rooms={len(h.get('rooms',[])):2d} furn={len(h['furniture'])}")
print("clue 家具合计", tot_clue)
# 每帧数据侧 hotspot
for f in fr["frames"]:
    print(f"data hotspots {f['id']}: {len(f.get('hotspots',[]))}")
