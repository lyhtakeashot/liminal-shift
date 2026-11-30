import sys,json
sys.stdout.reconfigure(encoding="utf-8")
man=json.load(open("_ref/art/_assets_extra/props_extra.json",encoding="utf-8"))["props"]
want={"跑道","课桌","黑板","讲台","课程表","图书角","荣誉榜","长凳","讲义筐"}
for m in man:
    if str(m.get("name")) in want:
        print(f"{m['name']:6s} {m['w']}x{m['h']}  {m.get('path','?')}  id={m.get('id')}")
