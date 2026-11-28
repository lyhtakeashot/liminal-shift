import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("data/frames.json",encoding="utf-8"))
print("world",d["world"],"safe",d["safe_top"],d["safe_bottom"],"start",d["start_frame"],d["start_pos"])
n=json.load(open("data/npc.json",encoding="utf-8"))
print(type(n), (list(n.keys())[:5] if isinstance(n,dict) else len(n)))
print(json.dumps(n if isinstance(n,list) else n.get("npcs"),ensure_ascii=False)[:600])
