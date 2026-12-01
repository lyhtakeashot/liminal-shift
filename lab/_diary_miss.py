import sys,json,re
sys.stdout.reconfigure(encoding="utf-8")
CJK=re.compile(r'[\u3400-\u9fff]')
s=open("scripts/l10n_en.gd",encoding="utf-8").read()
keys={json.loads('"%s"'%k) for k,_ in re.findall(r'"((?:[^"\\]|\\.)*)"\s*:\s*"((?:[^"\\]|\\.)*)"\s*,', s)}
d=open("scripts/diary_texts.gd",encoding="utf-8").read()
seen=set()
for m in re.finditer(r'"((?:[^"\\]|\\.)*)"', d):
    try: v=json.loads('"%s"'%m.group(1))
    except Exception: continue
    if CJK.search(v) and v not in keys and v not in seen:
        seen.add(v)
        print(repr(v))
print("---", len(seen))
