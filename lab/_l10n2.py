import json,sys
sys.stdout.reconfigure(encoding="utf-8")
pairs = [
("甲：沈家赔了三十块洋钿。","A: The Shens paid thirty silver dollars."),
("乙：三十块？不少了。","B: Thirty? That's not nothing."),
("甲：仁至义尽。陆家也认了。","A: They did right by them. The Lus took it."),
("乙：认了就好。这年头，肯赔钱的主儿不多。","B: Good that they took it. Not many pay up these days."),
("甲：民国十五年那场大水，你还记得？","A: You remember the great flood, the fifteenth year?"),
("乙：记得。冲走了陆家一个后生。","B: I do. Took a young man from the Lu family."),
("甲：听说就是那么没的。","A: That's how he went, they say."),
("乙：可不就是。水嘛，说来就来。","B: That's how. Water doesn't knock."),
("甲：西头两户为地界打起来了。","A: Two families at the west end went at each other over the boundary."),
("乙：动锄头了？判了几年？","B: Hoes? Did they get time for it?"),
("甲：动了。三号下午，姓王的先抡的。","A: They did. Afternoon of the third. Wang swung first."),
("乙：判了三年，当场就判了。人证物证都在。","B: Three years, sentenced on the spot. Witnesses and all."),
("甲：老辈子的事，谁还记得。","A: Who still remembers the old days."),
("乙：我阿爸提过一句，说陆家……","B: My father said something once, about the Lu family..."),
("甲：提什么提。地里的活还没干完。","A: Said what. The field isn't finished."),
("乙：也是。","B: Fair enough."),
("甲：这地基底下好像有东西。","A: Seems there's something under this foundation."),
("乙：什么东西？","B: Something what?"),
("甲：老人都这么说。挖的时候别往西边深了。","A: That's what the old people say. Don't dig deep on the west side."),
("乙：那就别挖了呗。","B: Then don't dig at all."),
("甲：这路口老塌。","A: This junction keeps caving in."),
("乙：年年补，年年塌。","B: Patched every year, caved every year."),
("甲：邪门。","A: Uncanny."),
("乙：邪门。","B: Uncanny."),
]
p="scripts/l10n_en.gd"
s=open(p,encoding="utf-8").read()
add="\n\t# ---- 旁听台词（6 处 × 4 句，逐句对齐 data/frames.json 的 hearsay）----\n"
for zh,en in pairs:
    if '"%s"'%zh in s: continue
    add+='\t"%s": "%s",\n'%(zh,en.replace('"','\\"'))
s=s.rstrip()
assert s.endswith("}")
s=s[:-1].rstrip("\n")+"\n"+add+"}\n"
open(p,"w",encoding="utf-8",newline="\n").write(s)
print("gossip EN added")

# 给配音子代理用的台词表（中英对照 + 音色）
d=json.load(open("data/frames.json",encoding="utf-8"))
voice={"a1_bang":"英文女生","a2_well":"英文女生","a2_field":"英文男声","a3_field":"英文女生","a4_site":"英文男声","a5_road":"英文女声"}
en_table=dict(pairs)
out=[]
for fr in d["frames"]:
    for z in fr.get("hearsay",[]):
        sc=z.get("scene")
        for i,l in enumerate(z.get("lines",[])):
            out.append({"scene":sc,"i":i,"zh":l,"en":en_table[l],"voice":"英文女生" if ("甲" in l or "乙" in l) and sc in ("a1_bang","a2_well","a3_field","a5_road") else "英文男声","frame":fr["id"]})
json.dump(out,open("lab/_voice_en_lines.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
print("voice lines:",len(out))
