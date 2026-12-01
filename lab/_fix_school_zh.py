import sys,json
sys.stdout.reconfigure(encoding="utf-8")
p="scripts/house_shape.gd"
s=open(p,encoding="utf-8").read()
fix={
"公告板":"公告板玻璃罩着三张纸。最上面那张是拆迁公告，落款「沈氏物业」，日期是下个月。下头那张被撕掉一半，只剩「补偿」两个字。",
"旧挂钟":"挂钟停在三点零五分，秒针还在原处抖。钟面玻璃有一道裂纹，裂痕里积着灰。",
"荣誉榜":"玻璃柜里贴着历年三好学生名单。最早那张纸已经发黄，字是毛笔写的；最新那张只贴了一半，剩下半张空着。",
"课程表":"课程表用图钉按在墙上，边角卷起来。周一到周五排得满，周末两格空着，铅笔写着两个字：「补课」。",
}
for name,zh in fix.items():
    # 只改 school 块里的那一行
    key='\t\t%s: ' % json.dumps(name,ensure_ascii=False)
    i=s.index('"school": {')
    j=s.index('},', i)
    seg=s[i:j]
    lines=seg.split("\n")
    for k,ln in enumerate(lines):
        if ln.startswith(key):
            lines[k]='\t\t%s: %s,' % (json.dumps(name,ensure_ascii=False), json.dumps(zh,ensure_ascii=False))
            break
    else:
        print("NOT FOUND", name); continue
    s=s[:i]+"\n".join(lines)+s[j:]
open(p,"w",encoding="utf-8",newline="").write(s)
# 复核
s2=open(p,encoding="utf-8").read()
i=s2.index('"school": {'); j=s2.index('},', i)
print(s2[i:j+1])
