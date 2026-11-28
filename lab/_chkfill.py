import sys,json
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
for f in d["frames"]:
    n=[s for s in f["shapes"] if s.get("label")=="崖"]
    print(f["id"],"cliff shapes",len(n),"fill rects",[s for s in n if s.get("type")=="rect"].__len__())
