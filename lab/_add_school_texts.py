import json,sys,re
sys.stdout.reconfigure(encoding="utf-8")

texts=[
("公告板","公告板玻璃罩着三张纸。最上面那张是拆迁公告，落款「沈氏物业」，日期是下个月。下头那张被撕掉一半，只剩「补偿」两个字。",
 "Notice board","Three notices sit under the glass of the board. The top one is a demolition notice signed Shen Property Management, dated next month. The one below it has been torn in half; all that is left of it are two words: compensation."),
("旧挂钟","挂钟停在三点零五分，秒针还在原处抖。钟面玻璃有一道裂纹，裂痕里积着灰。",
 "Old wall clock","The wall clock has stopped at five past three, its second hand still trembling where it stands. A crack runs across the glass, dust gathered in it."),
("荣誉榜","玻璃柜里贴着历年三好学生名单。最早那张纸已经发黄，字是毛笔写的；最新那张只贴了一半，剩下半张空着。",
 "Honour roll","Lists of honour students from past years are pasted inside the glass case. The oldest sheet has yellowed, its names written in brush; the newest one is only half pasted up, the rest of it blank."),
("课程表","课程表用图钉按在墙上，边角卷起来。周一到周五排得满，周末两格空着，铅笔写着两个字：「补课」。",
 "Timetable","The timetable is pinned to the wall, its corners curling. Monday to Friday are filled in; the two weekend slots are empty, with two words pencilled beside them: extra lessons."),
]

# 1) house_shape.gd 的 school 块
p="scripts/house_shape.gd"
s=open(p,encoding="utf-8").read()
anchor='\t\t"捐建牌匾": "牌匾四个字：捐资兴学。落款是沈明远。牌子背面有一行被擦掉的铅笔字，压痕还在——由建国经手。",\n'
assert anchor in s, "anchor missing"
add="".join('\t\t%s: %s,\n' % (json.dumps(zh,ensure_ascii=False), json.dumps(t,ensure_ascii=False)) for zh,_,_,t in texts)
s=s.replace(anchor, anchor+add, 1)
open(p,"w",encoding="utf-8",newline="").write(s)
print("house_shape patched")

# 2) l10n_en.gd：正文 + 标题
p2="scripts/l10n_en.gd"
s2=open(p2,encoding="utf-8").read()
keys={json.loads('"%s"'%k) for k,_ in re.findall(r'"((?:[^"\\]|\\.)*)"\s*:\s*"((?:[^"\\]|\\.)*)"\s*,', s2)}
new=[]
for zh,title,en,et in texts:
    if zh not in keys: new.append((zh,en))
    else: print("dup text:", zh)
    if title not in keys: new.append((title,et))
    else: print("dup title:", title)
body="\n".join('\t%s: %s,' % (json.dumps(k,ensure_ascii=False), json.dumps(v,ensure_ascii=False)) for k,v in new)
i=s2.rstrip().rfind("\n}")
s2=s2[:i+1]+body+"\n"+s2[i+1:]
open(p2,"w",encoding="utf-8",newline="").write(s2)
print("l10n_en appended:", len(new))
