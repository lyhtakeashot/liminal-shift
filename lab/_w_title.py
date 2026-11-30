# -*- coding: utf-8 -*-
import io
p = "_mdtest/title_check.gd"
s = io.open(p, encoding="utf-8").read()

# (1) 三个按钮：开始新游戏 / 语言 / 退出
a = '''	_ok(btns.size() == 2, "T1a 标题页一共只有 2 个按钮（实测 %d 个）" % btns.size())'''
b = '''	_ok(btns.size() == 3, "T1a 标题页一共 3 个按钮：开始新游戏 / 语言 / 退出（实测 %d 个）" % btns.size())
	# 语言按钮是 title_screen.gd 用代码建的（不进 .tscn），排在新游戏之后、退出之前
	var langb := inst.get_node_or_null("Stack/Menu/LanguageButton") as Button
	_ok(langb != null, "T1a 存在 Stack/Menu/LanguageButton（代码建，不在 .tscn 里）")
	if langb != null:
		print("  LANG_BUTTON_TEXT=%s index=%d" % [langb.text, langb.get_index()])
		_ok(langb.text == "Language · 中文 / English",
			"T1a 语言按钮文案 = Language · 中文 / English（实测 %s）" % langb.text)
		_ok(langb.get_index() == start.get_index() + 1 and langb.get_index() == quitb.get_index() - 1,
			"T1a 语言按钮夹在「开始新游戏」和「退出」之间")
		_ok(not langb.disabled, "T1a 语言按钮可点（不用 disabled 表达当前语言）")'''
assert s.count(a) == 1
s = s.replace(a, b)

# (2) 字形采样串带上语言按钮（那串里既有英文也有中文）
a = '''	samples += start.text + quitb.text + "时间轴"'''
b = '''	samples += start.text + quitb.text + (langb.text if langb != null else "") + "时间轴"'''
assert s.count(a) == 1
s = s.replace(a, b)

# (3) 焦点顺序：开始 → 语言 → 退出
a = '''	await _press(KEY_DOWN)
	_ok(root.gui_get_focus_owner() == quitb, "T1d ↓ 移到「退出」（实测 %s）" % _focus_name())
	await _press(KEY_UP)
	_ok(root.gui_get_focus_owner() == start, "T1d ↑ 回到「开始新游戏」（实测 %s）" % _focus_name())'''
b = '''	await _press(KEY_DOWN)
	_ok(root.gui_get_focus_owner() == langb, "T1d ↓ 移到「语言」（实测 %s）" % _focus_name())
	await _press(KEY_DOWN)
	_ok(root.gui_get_focus_owner() == quitb, "T1d ↓↓ 移到「退出」（实测 %s）" % _focus_name())
	await _press(KEY_UP)
	_ok(root.gui_get_focus_owner() == langb, "T1d ↑ 回到「语言」（实测 %s）" % _focus_name())
	await _press(KEY_UP)
	_ok(root.gui_get_focus_owner() == start, "T1d ↑↑ 回到「开始新游戏」（实测 %s）" % _focus_name())'''
assert s.count(a) == 1
s = s.replace(a, b)

# (4) 文件头注释跟着改（两个入口 → 三个入口）
a = "##   T1a 标题场景能 load，两个入口节点（开始新游戏 / 退出）存在且文案对；"
b = "##   T1a 标题场景能 load，三个入口节点（开始新游戏 / 语言 / 退出）存在且文案对；"
assert s.count(a) == 1
s = s.replace(a, b)

io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("title_check updated")
