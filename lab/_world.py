import sys, json
sys.stdout.reconfigure(encoding="utf-8")
fr=json.load(open("data/frames.json",encoding="utf-8"))
for f in fr["frames"]:
    w=f.get("world",{})
    print(f["id"], "world", w.get("width"), "x", w.get("height"), "-> max_off_y", max(0,(w.get("height",720)-720)))
