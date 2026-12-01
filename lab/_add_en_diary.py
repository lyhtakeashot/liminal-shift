import sys,json
sys.stdout.reconfigure(encoding="utf-8")
pairs=[
("到此为止。后面空白。","That is all. The rest is blank."),
("这一处不许有任何注解。","Nothing is to be written on this page."),
("假本/真本","Copy / Original"),
("一本没有封皮的旧账。民国十六年那页只记着一行：「陆婶来，取去伍元」。",
 "A coverless old account book. The page for the sixteenth year of the Republic carries a single line: Aunt Lu came, took away five yuan."),
("民国三十五年那页记满四笔：「陆先生来，取去」。",
 "The page for the thirty-fifth year of the Republic is filled with four entries: Mr. Lu came, took it away."),
("同一双手，记了十九年。","The same hand, kept for nineteen years."),
("复刻一份在背包里","A copy is kept in your bag."),
("磨坊柜台上的誊清本，字迹整齐得不像日常记账；",
 "The fair copy on the mill counter, written so neatly it does not look like day-to-day bookkeeping;"),
("墙基暗龛里的原稿有四处涂改。两本对照可读。",
 "The original from the wall niche has four corrections. Read the two together."),
("磨坊柜台上的誊清本，字迹整齐得不像日常记账。",
 "The fair copy on the mill counter, written so neatly it does not look like day-to-day bookkeeping."),
("柜上只有这一本，没有别的本子可以对。",
 "Only this one sits on the counter; there is no other copy to compare it with."),
("磨坊 · 院里","Mill - courtyard"),
]
p="scripts/l10n_en.gd"
s=open(p,encoding="utf-8").read()
body="\n".join('\t%s: %s,' % (json.dumps(k,ensure_ascii=False), json.dumps(v,ensure_ascii=False)) for k,v in pairs)
i=s.rstrip().rfind("\n}")
open(p,"w",encoding="utf-8",newline="").write(s[:i+1]+body+"\n"+s[i+1:])
print("added", len(pairs))
