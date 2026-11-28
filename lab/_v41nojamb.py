import json,sys
sys.stdout.reconfigure(encoding="utf-8")
S=32.0
d=json.load(open("data/frames.json",encoding="utf-8"))
for fr in d["frames"]:
    jamb=[s for s in fr["shapes"] if "jamb" in str(s.get("note",""))]
    if jamb:
        print(fr["id"], "jamb shapes:", [(s["note"], min(p[0] for p in s["points"])/S, min(p[1] for p in s["points"])/S, max(p[0] for p in s["points"])/S, max(p[1] for p in s["points"])/S) for s in jamb])
    fr["shapes"]=[s for s in fr["shapes"] if "jamb" not in str(s.get("note",""))]
json.dump(d,open("data/frames.json","w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
print("ALL jamb shapes removed")
