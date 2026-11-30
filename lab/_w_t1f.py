# -*- coding: utf-8 -*-
import io
p = "_mdtest/title_check.gd"
s = io.open(p, encoding="utf-8").read()
a = '''	# ── T2 真走一遍新游戏路径 ─────────────────────────────────'''
b = '''	# ── T1f 语言按钮：点一下整页立刻换，再点一下逐字还原 ─────────
	# 语言状态是 static，-s 下没有 autoload 也读得到（见 scripts/l10n.gd 的 l10n_*）
	var L10nS := preload("res://scripts/l10n.gd")
	L10nS.l10n_set_lang("zh")
	await process_frame
	langb.emit_signal("pressed")
	await process_frame
	_ok(L10nS.l10n_is_en(), "T1f 点一下切到英文")
	_ok(start.text == "New Game", "T1f 入口文案跟着换（实测 %s）" % start.text)
	_ok(title_label.text == "SHIFT", "T1f 标题跟着换（实测 %s）" % title_label.text)
	_ok(langb.text == "Language · English", "T1f 语言按钮自己的文案也换（实测 %s）" % langb.text)
	langb.emit_signal("pressed")
	await process_frame
	_ok(not L10nS.l10n_is_en(), "T1f 再点一下切回中文")
	_ok(start.text == "开始新游戏", "T1f 入口文案逐字还原（实测 %s）" % start.text)
	_ok(title_label.text == "SHIFT · 换班", "T1f 标题逐字还原（实测 %s）" % title_label.text)
	_ok(langb.text == "Language · 中文 / English", "T1f 语言按钮文案逐字还原（实测 %s）" % langb.text)

	# ── T2 真走一遍新游戏路径 ─────────────────────────────────'''
assert s.count(a) == 1
s = s.replace(a, b)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("T1f added")
