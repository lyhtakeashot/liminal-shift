import sys,re,json
sys.stdout.reconfigure(encoding="utf-8")
src=open("scripts/l10n_en.gd",encoding="utf-8").read()
cjk=re.compile(r'[\u3400-\u9fff\uf900-\ufaff]')
# 抓 "key": "value", 形式的行（值里可能含转义）
rows=re.findall(r'"((?:[^"\\]|\\.)*)"\s*:\s*"((?:[^"\\]|\\.)*)"\s*,', src)
bad=[]
for k,v in rows:
    kk=json.loads('"%s"'%k); vv=json.loads('"%s"'%v)
    if cjk.search(vv):
        bad.append((kk,vv))
print("total entries:", len(rows))
print("with CJK:", len(bad))
for k,v in bad[:40]:
    print("  KEY:", k[:40])
    print("  VAL:", v[:120])
