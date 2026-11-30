# -*- coding: utf-8 -*-
import io
p = "_mdtest/l10n_check.gd"
s = io.open(p, encoding="utf-8").read()

# (a) 标点集收窄到任务书 §1.4 说的那几类（「·」「…」「——」英文里正常使用）
a = '''const CN_PUNCT := ["。", "，", "、", "「", "」", "“", "”", "‘", "’", "；", "：", "？", "！",
	"（", "）", "《", "》", "…", "——", "·"]'''
b = '''const CN_PUNCT := ["。", "，", "、", "「", "」", "“", "”", "‘", "’", "；", "：", "？", "！",
	"（", "）", "《", "》"]'''
assert s.count(a) == 1
s = s.replace(a, b)

# (b) 结局那一段改成「选项表（中文常量，逐条翻）」；build() 的输出改到 L1 里现算
a = "\t_cases_ending(out)\n"
b = "\t_cases_options(out)\n"
assert s.count(a) == 1
s = s.replace(a, b)

# (c) 整个 _cases_ending 换成 _cases_options + _cases_ending_live
start = s.find("## 结局：固定两句 + 两个出口 + 三个变体的整篇 + 归档抬头 + 选项表。")
end = s.find("## 各界面手写文案（hud 提示、归档表、收束提示、标题页、书页提示）。")
assert start > 0 and end > start
new = '''## 归档表的四个单选表 + 两个出口 —— 这些**选项串**是 EndingStore 的常量，
## 会原样画进格子，所以要逐个翻（存盘仍存中文，只在渲染时翻）。
func _cases_options(out: Array) -> void:
	for table_name in ["MOTIVES", "INTENTS", "CASE_KINDS", "EARLIEST", "BURIAL", "COUNTS", "EXITS"]:
		var arr: Array = _option_table(String(table_name))
		for i in arr.size():
			out.append(["option %s[%d]" % [table_name, i], String(arr[i]), false])


## 结局正文：**必须在英文态现算**。
## `EndingReport.build()` 是在函数内部翻译模板的（`_tr("最早一具：%s。") % 年份`），
## 出来的已经是插值完的整句 —— 拿成品串回表里查必然查不到，只能查「输出里有没有 CJK」。
## 返回 [[标签, 英文成品], ...]。
func _cases_ending_live() -> Array:
	var out: Array = []
	for i in EndingReport.fixed_lines().size():
		out.append(["ending.fixed[%d]" % i, String(EndingReport.fixed_lines()[i])])
	out.append(["ending.exit 已归档", EndingReport.exit_text("已归档")])
	out.append(["ending.exit 存疑", EndingReport.exit_text("存疑")])

	var sts := [
		["jia", {"case_1951": "债务纠纷", "earliest": "1926", "burial": "井下",
			"count": "三", "exit_choice": "已归档", "frame_year": 2026}],
		["yi", {"case_1951": "杀人灭口", "earliest": "1926", "burial": "井下",
			"count": "三", "exit_choice": "存疑", "frame_year": 1951}],
		["bing_empty", {"case_1951": "杀人灭口", "earliest": "", "burial": "",
			"count": "", "exit_choice": "", "frame_year": 1976}],
		["bing_unknown", {"case_1951": "无法确定", "earliest": "无法确定",
			"burial": "补丁下", "count": "无法确定", "exit_choice": "", "frame_year": 2001}],
	]
	for st in sts:
		var tag := String(st[0])
		var rep: Dictionary = EndingReport.build(st[1])
		var lines: Array = rep["lines"]
		for i in lines.size():
			out.append(["ending.%s.lines[%d]" % [tag, i], String(lines[i])])
		out.append(["ending.%s.archivist" % tag, String(rep["archivist"])])
		out.append(["ending.%s.place" % tag, String(rep["place"])])
		out.append(["ending.%s.event" % tag, String(rep["event"])])
		out.append(["ending.%s.exit_text" % tag, String(rep["exit_text"])])
	return out


'''
s = s[:start] + new + s[end:]

# (d) _l1 重写
start = s.find("## L1：英文模式下，上面**每一条**玩家看得见的文案都不许含 CJK。")
end = s.find("# ---- L2 ---")
assert start > 0 and end > start
new = '''## L1：英文模式下，**每一条**玩家看得见的文案都不许含 CJK。
## 缺词条时 `l10n_t()` 回退中文 ⇒ 立刻红 —— 这是本门禁最重要的一条。
##
## 分两批查：
##   ① 中文原文逐条过 `l10n_t()` / `t_block()`（能验证「查得到」）
##   ② 结局区在英文态**现算**（build() 内部翻译，成品串回查无意义），只查输出
func _l1(cases: Array) -> void:
	L10nS.l10n_set_lang("en")

	# 自检：故意没翻译的句子必须被判红，证明检测器不是摆设。
	_ok(_has_cjk(L10nS.l10n_t("这句故意没有翻译")),
		"L1-selftest 未翻译的句子会被判红（检测器有效）")

	var bad_text: Array = []
	var bad_shape: Array = []
	var n := 0
	for c in cases:
		var zh := String(c[1])
		var is_block := bool(c[2])
		var en := L10nS.l10n_block(zh) if is_block else L10nS.l10n_t(zh)
		n += 1
		if en.strip_edges().is_empty() and not zh.strip_edges().is_empty():
			bad_text.append(["EMPTY", String(c[0]), zh])
		elif _has_cjk(en):
			bad_text.append(["CJK", String(c[0]), zh])
		if is_block:
			if en.count("\\n") != zh.count("\\n"):
				bad_shape.append(["LINECOUNT", String(c[0]), zh])
			# `{{旧|新}}` 是 diary_markup 的标记，翻译必须原样穿过
			if en.count("{{") != zh.count("{{"):
				bad_shape.append(["MARKUP", String(c[0]), zh])

	for c in _cases_ending_live():
		n += 1
		var en2 := String(c[1])
		if en2.strip_edges().is_empty():
			bad_text.append(["EMPTY", String(c[0]), "(live)"])
		elif _has_cjk(en2):
			bad_text.append(["CJK", String(c[0]), en2])

	_ok(bad_text.is_empty(), "L1a 英文模式：%d 条文案无 CJK / 无空值" % n)
	_ok(bad_shape.is_empty(), "L1b 英文模式：多行块行数一致、{{}} 标记未被破坏")
	for b in bad_text:
		report.append("L1 %s | %s | %s" % [b[0], b[1], b[2]])
	for b in bad_shape:
		report.append("L1 %s | %s | %s" % [b[0], b[1], b[2]])


'''
s = s[:start] + new + s[end:]
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("gate rewritten")
