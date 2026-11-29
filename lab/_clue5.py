import sys
sys.stdout.reconfigure(encoding="utf-8")
p="scripts/diary_texts.gd"
s=open(p,encoding="utf-8").read()
old='''		"text": "一本没有封皮的旧账。民国十六年那页只记着"陆婶来，取去伍元"；"
			+ "民国三十五年那页记满四笔"陆先生来，取去"。"
			+ "同一双手，记了十九年。",'''
new='''		"text": "一本没有封皮的旧账。民国十六年那页只记着一行：「陆婶来，取去伍元」。"
			+ "民国三十五年那页记满四笔：「陆先生来，取去」。"
			+ "同一双手，记了十九年。",'''
assert old in s
s=s.replace(old,new,1)
open(p,"w",encoding="utf-8",newline="\n").write(s)
print("quotes fixed")
