import sys,json
sys.stdout.reconfigure(encoding="utf-8")
p="scripts/l10n_en.gd"
s=open(p,encoding="utf-8").read()
pairs=[("祖宗牌位","Ancestral tablets"),("灶台","Stove"),("八仙桌","Square table"),
("彩电柜","TV cabinet"),("储物柜","Storage cabinet"),("牌位","Tablets"),
("双人床","Double bed"),("酒坛","Wine jars"),("货架","Shelves")]
body="\n".join('\t%s: %s,' % (json.dumps(k,ensure_ascii=False), json.dumps(v,ensure_ascii=False)) for k,v in pairs)
i=s.rstrip().rfind("\n}")
s2=s[:i+1]+body+"\n"+s[i+1:]
open(p,"w",encoding="utf-8",newline="").write(s2)
print("inserted", len(pairs))
