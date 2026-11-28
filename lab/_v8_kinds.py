import json,io,collections
fr=json.load(io.open(r"data\frames.json",encoding="utf-8"))
c=collections.Counter()
for f in fr["frames"]:
    for s in f["shapes"]:
        c[(s.get("type"),s.get("label",""),bool(s.get("road",False)),bool(s.get("solid",False)))]+=1
out=["# shape 种类 (type,label,road,solid) -> 次数"]
for k,v in sorted(c.items(), key=lambda kv:-kv[1]):
    out.append("%s x%d"%(str(k),v))
out.append("")
out.append("# npc.json 结构")
n=json.load(io.open(r"data\npc.json",encoding="utf-8"))
out.append("top keys: %s"%list(n.keys()))
out.append(json.dumps(n["npcs"][0],ensure_ascii=False))
out.append("npcs: "+", ".join("%s@%s frames=%s"%(x.get("id"),x.get("pos"),x.get("frames") or x.get("frame")) for x in n["npcs"]))
io.open(r"lab\_v8_kinds.txt","w",encoding="utf-8").write("\n".join(out))
