import sys
sys.stdout.reconfigure(encoding="utf-8")

# ---------- diary_texts.gd ----------
p="scripts/diary_texts.gd"
s=open(p,encoding="utf-8").read()

if "zhou_pair" not in s:
    anchor = 'static func book(book_id: String) -> Dictionary:'
    ins = '''## 周有田的往来账（A5 校史室那只木箱里翻出来的）。
## 两页都是真页：左＝民国十六年那一页，右＝民国三十五年那一页，相隔十九年。
## 没有"假本/真本"之分，所以标题不用 假本/真本 那套。
static func zhou_pair() -> Dictionary:
	return {"fake": ZHOU_EARLY, "raw": ZHOU_LEDGER,
		"left_title": "民国十六年 · 前页", "right_title": "民国三十五年 · 后页"}


static func zhou_evidence(year: int) -> Dictionary:
	return {
		"key": "《周有田往来账》",
		"name": "《周有田往来账》",
		"source": "学校 · %d" % year,
		"year": year,
		"text": "一本没有封皮的旧账。民国十六年那页只记着"陆婶来，取去伍元"；"
			+ "民国三十五年那页记满四笔"陆先生来，取去"。"
			+ "同一双手，记了十九年。",
	}


## 按 book id 取对应证物卡（`diary_view.collect_copy` 用）。
static func evidence_for(book_id: String, year: int, single: bool) -> Dictionary:
	match book_id:
		"zhou_ledger":
			return zhou_evidence(year)
		"mill_fake":
			return mill_fake_evidence(year)
		_:
			return mill_fake_evidence(year) if single else mill_evidence(year)


'''
    s=s.replace(anchor, ins+anchor,1)

# book() 增加一个分支
old='''		"mill_fake":
			return mill_fake_only()
		_:
			return {}'''
new='''		"mill_fake":
			return mill_fake_only()
		"zhou_ledger":
			return zhou_pair()
		_:
			return {}'''
if old in s:
    s=s.replace(old,new,1); print("book() patched")
else:
    print("book() MISS")
open(p,"w",encoding="utf-8",newline="\n").write(s)

# ---------- diary_view.gd ----------
p="scripts/diary_view.gd"
s=open(p,encoding="utf-8").read()
if "_book_key" not in s:
    s=s.replace('''func collect_copy(year: int) -> int:
	var e := DiaryTexts.mill_fake_evidence(year) if _single else DiaryTexts.mill_evidence(year)''',
'''func collect_copy(year: int) -> int:
	var e := DiaryTexts.evidence_for(_book_key, year, _single)''',1)
    s=s.replace('''	var f = tl.current()
	show_pair(''','''	var f = tl.current()
	_book_key = book_id
	show_pair(''',1)
    s=s.replace('''func _book_id_at(tl) -> String:''','''## 当前翻开的书是哪一本（`book()` 的 id）。collect_copy 用它决定入档哪张卡。
var _book_key := "mill"


func _book_id_at(tl) -> String:''',1)
    open(p,"w",encoding="utf-8",newline="\n").write(s)
    print("diary_view patched")
else:
    print("diary_view already patched")
