import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
for fr in d["frames"]:
    fr["shapes"]=[s for s in fr["shapes"] if not str(s.get("note","")).startswith("v39 jamb")]
json.dump(d,open("data/frames.json","w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=2)
print("jambs removed")
