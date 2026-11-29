extends SceneTree

## 标题界面自检（2026-11-29 重做后同步：封面美术 + 设置浮层 + 语言下拉）
##
## 验这些事：
##   T3  项目设置 run/main_scene 指向标题场景
##   T1a 场景能 load；三个入口（开始游戏 / 设置 / 退出）+ 设置浮层五个控件都在，文案对；
##       树里**不许出现名为「继续」的按钮**（F1b：那个入口承诺了它做不到的事）
##   T1b 「开始游戏」始终可用；浮层打开时三个入口的焦点被摘掉（focus_mode=NONE）
##   T1c 字体：标题/按钮解析到的就是项目主题字体（同一族 NotoSansSC-VF），
##       底层 FontFile 关着系统兜底；中英两套文案里每个字都有字形（豆腐块的正面判据）
##   T1d 键盘：↑↓ 在三个入口之间移动焦点，不依赖鼠标
##   T1e 布局：标题块水平居中且在中上部安全区；按钮块水平居中、贴着屏幕中线；
##       标题块和按钮块不重叠
##   T1f 设置浮层：打开 → 语言行 → 下拉 → 选 English，整页立刻变英文；
##       再选回简体中文，逐字还原；Esc 先收下拉、再关浮层
##   T1g 中英往返切 3 次，L10n 的内存态与 user://settings.cfg 的落盘值始终一致
##   T2  真走一遍「开始游戏」：造存档 → 点入口 → 场景真的换成 Main，存档被清空
##   T5  --shots 模式（**不带 --headless**）截图并数标题区墨量
##
## 跑法（只跑断言）：
##   godot --headless --path . -s res://_mdtest/title_check.gd
## 跑法（额外截图，要开窗口）：
##   godot --path . -s res://_mdtest/title_check.gd -- --shots
##
## 日志里 `Failed to open user://logs` / `Failed to read the root certificate store`
## 是沙箱噪声，不是失败。

const TITLE_SCENE := "res://scenes/title.tscn"
const MAIN_SCENE := "res://scenes/main.tscn"
const SHOT_PATH := "res://lab/_shots/title.png"
const THEME_FONT := "res://assets/fonts/NotoSansSC-400.tres"
const FONT_FILE := "res://assets/fonts/NotoSansSC-VF.ttf"

const EvidenceStore = preload("res://scripts/evidence_store.gd")
const EndingStore = preload("res://scripts/ending_store.gd")
const L10nS = preload("res://scripts/l10n.gd")

var fails := 0
var want_shots := false


func _ok(cond: bool, label: String) -> void:
	print(("PASS " if cond else "FAIL ") + label)
	if not cond:
		fails += 1


func _init() -> void:
	want_shots = OS.get_cmdline_user_args().has("--shots")
	call_deferred("_run")


func _run() -> void:
	print("  USER_DATA_DIR=%s" % OS.get_user_data_dir())
	# ── T3 项目设置 ────────────────────────────────────────────
	var main_scene := str(ProjectSettings.get_setting("application/run/main_scene", ""))
	print("  run/main_scene=%s" % main_scene)
	_ok(main_scene == TITLE_SCENE, "T3 run/main_scene 指向 %s" % TITLE_SCENE)

	# ── T1a 场景能 load、节点齐 ─────────────────────────────────
	var ps: PackedScene = load(TITLE_SCENE)
	_ok(ps != null, "T1a %s 能 load" % TITLE_SCENE)
	if ps == null:
		print("TITLE_CHECK_DONE fails=%d" % fails)
		quit(1)
		return
	var inst: Control = ps.instantiate()
	_ok(inst != null, "T1a 能 instantiate")
	root.add_child(inst)
	await process_frame
	await process_frame

	var start := inst.get_node_or_null("Menu/StartButton") as Button
	var setb := inst.get_node_or_null("Menu/SettingsButton") as Button
	var quitb := inst.get_node_or_null("Menu/QuitButton") as Button
	var title_label := inst.get_node_or_null("Header/TitleLabel") as Label
	var name_label := inst.get_node_or_null("Header/NameLabel") as Label
	var subtitle_label := inst.get_node_or_null("Header/SubtitleLabel") as Label
	var hint_label := inst.get_node_or_null("HintLabel") as Label
	var layer := inst.get_node_or_null("SettingsLayer") as Control
	var panel := inst.get_node_or_null("SettingsLayer/Panel") as PanelContainer
	var stab := inst.get_node_or_null("SettingsLayer/Panel/Margin/Body/HeadRow/SettingsTitle") as Label
	var langb := inst.get_node_or_null("SettingsLayer/Panel/Margin/Body/LangButton") as Button
	var drop := inst.get_node_or_null("SettingsLayer/Panel/Margin/Body/Dropdown") as Control
	var zhb := inst.get_node_or_null("SettingsLayer/Panel/Margin/Body/Dropdown/DropdownBox/ZhButton") as Button
	var enb := inst.get_node_or_null("SettingsLayer/Panel/Margin/Body/Dropdown/DropdownBox/EnButton") as Button
	var backb := inst.get_node_or_null("SettingsLayer/Panel/Margin/Body/FootRow/BackButton") as Button
	var bg := inst.get_node_or_null("Background") as TextureRect

	_ok(start != null and setb != null and quitb != null, "T1a 三个入口节点齐（开始游戏/设置/退出）")
	_ok(title_label != null and name_label != null and subtitle_label != null,
		"T1a 标题块齐（SHIFT / 中名 / 副标题）")
	_ok(layer != null and panel != null and stab != null and langb != null and drop != null
		and zhb != null and enb != null and backb != null,
		"T1a 设置浮层节点齐（面板/标题/语言行/下拉/两项/返回）")
	if start == null or setb == null or quitb == null or langb == null or enb == null \
		or zhb == null or panel == null or title_label == null or name_label == null:
		print("TITLE_CHECK_DONE fails=%d" % fails)
		quit(1)
		return

	print("  BUTTON_TEXTS=[%s, %s, %s]" % [start.text, setb.text, quitb.text])
	_ok(start.text == "开始游戏", "T1a 入口 1 文案=开始游戏（实测 %s）" % start.text)
	_ok(setb.text == "设置", "T1a 入口 2 文案=设置（实测 %s）" % setb.text)
	_ok(quitb.text == "退出", "T1a 入口 3 文案=退出（实测 %s）" % quitb.text)
	_ok(not (OS.has_feature("web") and quitb.visible),
		"T1a 非 Web 下「退出」可见 / Web 下隐藏（实测 visible=%s）" % str(quitb.visible))

	# F1b：整棵树里都不许再有「继续」按钮（名字和行为对不上的入口，宁缺勿滥）
	var stale: Array[String] = []
	_collect_named_buttons(inst, "继续", stale)
	_ok(stale.size() == 0, "T1a 不存在名为「继续」的按钮（实测 %d 个）" % stale.size())

	var btns: Array[String] = []
	_collect_buttons(inst, btns)
	print("  ALL_BUTTONS=%d %s" % [btns.size(), str(btns)])
	# 3 个标题入口 + 浮层 4 个（语言行 / 简体中文 / English / 返回）
	_ok(btns.size() == 7, "T1a 全树 7 个按钮（3 入口 + 4 浮层控件，实测 %d 个）" % btns.size())

	_ok(title_label.text == "SHIFT", "T1a 主标题 = SHIFT（实测 %s）" % title_label.text)
	_ok(name_label.text == "阈限迁移", "T1a 中文名 = 阈限迁移（实测 %s）" % name_label.text)
	_ok(langb.text == "语言：简体中文 ▼", "T1a 语言行 = 语言：简体中文 ▼（实测 %s）" % langb.text)
	_ok(stab.text == "设置", "T1a 浮层标题 = 设置（实测 %s）" % stab.text)
	_ok(zhb.text == "简体中文" and enb.text == "English",
		"T1a 下拉两项 = 简体中文 / English（实测 %s / %s）" % [zhb.text, enb.text])
	# 浮层默认关着：进游戏先看到封面和三个入口
	_ok(not layer.visible, "T1a 设置浮层默认不可见")
	_ok(not drop.visible, "T1a 语言下拉默认不可见")

	# 背景 = 正式美术封面（等比铺满，不留黑边）
	_ok(bg != null and bg.texture != null
		and String(bg.texture.resource_path).ends_with("cover_plain_1260x1000.png"),
		"T1a 背景用 assets/art/cover_plain_1260x1000.png（实测 %s）" % (
			str(bg.texture.resource_path) if bg != null and bg.texture != null else "null"))
	if bg != null:
		_ok(bg.stretch_mode == TextureRect.STRETCH_KEEP_ASPECT_COVERED,
			"T1a 背景等比铺满（STRETCH_KEEP_ASPECT_COVERED，实测 %d）" % bg.stretch_mode)

	# ── T1c 字体（豆腐块的正面判据）─────────────────────────────
	var f_title := title_label.get_theme_font("font")
	var f_theme := name_label.get_theme_font("font")
	var f_btn := start.get_theme_font("font")
	_ok(f_theme != null and f_theme.resource_path == THEME_FONT,
		"T1c 主题字体 = %s（实测 %s）" % [THEME_FONT,
			f_theme.resource_path if f_theme != null else "null"])
	_ok(f_btn != null and f_btn.resource_path == THEME_FONT,
		"T1c 按钮字体 = %s（实测 %s）" % [THEME_FONT,
			f_btn.resource_path if f_btn != null else "null"])
	# 标题是同一个 FontFile 派的 FontVariation（只加字距）—— 不许引入新字体
	var fv_title := f_title as FontVariation
	var fv_theme := f_theme as FontVariation
	var base_title := (fv_title.base_font if fv_title != null else null) as FontFile
	var base_theme := (fv_theme.base_font if fv_theme != null else null) as FontFile
	_ok(base_title != null and base_theme != null and base_title == base_theme,
		"T1c 标题变体与主题字体同源（同一个 FontFile，实测 %s / %s）" % [
			base_title.resource_path if base_title != null else "null",
			base_theme.resource_path if base_theme != null else "null"])
	_ok(base_title != null and base_title.resource_path == FONT_FILE,
		"T1c 底层字体文件 = %s" % FONT_FILE)
	_ok(base_theme != null and not base_theme.allow_system_fallback,
		"T1c 底层 FontFile 关着系统兜底（没有系统字体可补 ⇒ Web 上也不会假绿）")
	# 语言行那个箭头：项目字体**没有** U+25BE（▾），只有 U+25BC（▼）——
	# 用 ▾ 会画成豆腐块。这里把「用的就是 ▼」钉死。
	_ok(base_theme != null and base_theme.has_char(0x25BC),
		"T1c 字体有 U+25BC ▼（下拉箭头）")
	_ok(base_theme != null and not base_theme.has_char(0x25BE),
		"T1c 字体确实没有 U+25BE ▾（所以语言行故意用 ▼）")

	var missing: Array[String] = []
	var samples := _sample_texts(inst)
	print("  TITLE_CJK_SAMPLED_ZH=%d" % samples.length())
	_check_glyphs(base_theme, samples, "中文态", missing)

	# 英文态再来一遍：英文值也不许出现字体里没有的字（比如全角标点混进来）
	L10nS.l10n_set_lang("en")
	inst.call("_refresh_text")
	await process_frame
	var samples_en := _sample_texts(inst)
	print("  TITLE_CJK_SAMPLED_EN=%d" % samples_en.length())
	_ok(name_label.text == "LIMINAL SHIFT", "T1c 英文态中名 = LIMINAL SHIFT（实测 %s）" % name_label.text)
	_check_glyphs(base_theme, samples_en, "英文态", missing)
	print("  TITLE_MISSING_GLYPHS=%d" % missing.size())
	_ok(missing.size() == 0, "T1c 标题界面用到的字都有字形（缺 %s）" % "".join(missing))
	L10nS.l10n_set_lang("zh")
	inst.call("_refresh_text")
	await process_frame

	# ── T1b 入口可用性 ─────────────────────────────────────────
	var cleaned := _wipe_saves()
	print("  SAVE_CLEANUP 删掉 %d 个存档文件" % cleaned)
	_ok(not start.disabled and start.focus_mode != Control.FOCUS_NONE,
		"T1b 「开始游戏」始终可点、可聚焦（disabled=%s focus_mode=%d）" % [
			str(start.disabled), start.focus_mode])

	# ── T1e 布局：标题在中上部，按钮块贴中线，两块不重叠 ─────────
	var vp := root.get_visible_rect().size
	var cx := vp.x * 0.5
	var tl_r := title_label.get_global_rect()
	var nl_r := name_label.get_global_rect()
	var sl_r := subtitle_label.get_global_rect()
	var menu_r := (inst.get_node("Menu") as Control).get_global_rect()
	print("  VIEWPORT=%s title=%s name=%s menu=%s" % [
		str(vp), str(tl_r), str(nl_r), str(menu_r)])
	_ok(absf(tl_r.get_center().x - cx) <= 2.0,
		"T1e 主标题水平居中（cx=%.1f，屏幕中线=%.1f）" % [tl_r.get_center().x, cx])
	_ok(absf(nl_r.get_center().x - cx) <= 2.0, "T1e 中文名水平居中（cx=%.1f）" % nl_r.get_center().x)
	_ok(absf(sl_r.get_center().x - cx) <= 2.0, "T1e 副标题水平居中（cx=%.1f）" % sl_r.get_center().x)
	_ok(absf(menu_r.get_center().x - cx) <= 2.0,
		"T1e 按钮块水平居中（cx=%.1f）" % menu_r.get_center().x)
	# 标题压在中上部：整块标题（SHIFT + 中名 + 副标题）的中心在屏幕上半
	var head_bottom := sl_r.end.y
	_ok(tl_r.position.y >= 0.0 and head_bottom < vp.y * 0.45,
		"T1e 标题块在中上部安全区（%.1f → %.1f，上限 %.1f）" % [
			tl_r.position.y, head_bottom, vp.y * 0.45])
	# 按钮块压在下半屏（底部暗渐变托住它），别盖住标题、也别顶到底部提示行
	var menu_cy := menu_r.get_center().y
	_ok(menu_cy > vp.y * 0.5 and menu_r.end.y < vp.y - 60.0,
		"T1e 按钮块落在下半屏且不顶到提示行（cy=%.1f，底边=%.1f < %.1f）" % [
			menu_cy, menu_r.end.y, vp.y - 60.0])
	_ok(head_bottom <= menu_r.position.y,
		"T1e 标题块和按钮块不重叠（%.1f ≤ %.1f）" % [head_bottom, menu_r.position.y])
	# 三颗按钮等宽、等距、都装得下文案
	_ok(menu_r.size.x >= 340.0 - 0.5,
		"T1e 按钮块宽够放三颗 340px 按钮（实测 %.1f）" % menu_r.size.x)

	# ── T5 截图（要窗口）：抓「首次启动」的样子
	if want_shots:
		await _shoot(inst, title_label)

	# ── T1d 键盘 ↑↓ 移动焦点 ───────────────────────────────────
	start.grab_focus()
	await process_frame
	_ok(root.gui_get_focus_owner() == start, "T1d grab_focus 落在「开始游戏」")
	await _press(KEY_DOWN)
	_ok(root.gui_get_focus_owner() == setb, "T1d ↓ 移到「设置」（实测 %s）" % _focus_name())
	await _press(KEY_DOWN)
	_ok(root.gui_get_focus_owner() == quitb, "T1d ↓↓ 移到「退出」（实测 %s）" % _focus_name())
	await _press(KEY_UP)
	_ok(root.gui_get_focus_owner() == setb, "T1d ↑ 回到「设置」（实测 %s）" % _focus_name())
	await _press(KEY_UP)
	_ok(root.gui_get_focus_owner() == start, "T1d ↑↑ 回到「开始游戏」（实测 %s）" % _focus_name())

	# ── T1f 设置浮层：打开 → 语言行 → 下拉 → 切英文 → 切回 ───────
	L10nS.l10n_set_lang("zh")
	inst.call("_refresh_text")
	await process_frame
	setb.emit_signal("pressed")
	await process_frame
	_ok(layer.visible, "T1f 点「设置」打开浮层")
	_ok(root.gui_get_focus_owner() == langb, "T1f 打开浮层后焦点落在语言行（实测 %s）" % _focus_name())
	# 浮层开着时，背后的三个入口必须同时摘掉焦点（Godot 4.7 里 disabled 的按钮
	# 仍可能被方向键选中，所以这里要求 focus_mode 真的是 NONE，不是 disabled）
	_ok(start.focus_mode == Control.FOCUS_NONE and setb.focus_mode == Control.FOCUS_NONE
		and quitb.focus_mode == Control.FOCUS_NONE,
		"T1f 浮层打开时三个入口 focus_mode=NONE（实测 %d/%d/%d）" % [
			start.focus_mode, setb.focus_mode, quitb.focus_mode])

	langb.emit_signal("pressed")
	await process_frame
	_ok(drop.visible, "T1f 点语言行弹出下拉")
	_ok(root.gui_get_focus_owner() == zhb,
		"T1f 下拉展开时焦点落在当前语言项（实测 %s）" % _focus_name())

	enb.emit_signal("pressed")
	await process_frame
	_ok(L10nS.l10n_is_en(), "T1f 选 English 后语言真的切了")
	_ok(not drop.visible, "T1f 选完自动收起下拉")
	_ok(start.text == "Start Game", "T1f 入口文案跟着换（实测 %s）" % start.text)
	_ok(setb.text == "Settings", "T1f 设置入口跟着换（实测 %s）" % setb.text)
	_ok(quitb.text == "Quit", "T1f 退出入口跟着换（实测 %s）" % quitb.text)
	_ok(title_label.text == "SHIFT" and name_label.text == "LIMINAL SHIFT",
		"T1f 标题跟着换（实测 %s / %s）" % [title_label.text, name_label.text])
	_ok(stab.text == "Settings", "T1f 浮层标题跟着换（实测 %s）" % stab.text)
	_ok(langb.text == "Language: English ▼",
		"T1f 语言行 = Language: English ▼（实测 %s）" % langb.text)
	_ok(zhb.text == "Simplified Chinese", "T1f 下拉中文项跟着翻（实测 %s）" % zhb.text)

	# Esc：第一下收下拉、第二下关浮层（标题页本身不接 Esc）
	langb.emit_signal("pressed")
	await process_frame
	_ok(drop.visible, "T1f 再点语言行可以重新展开")
	await _press(KEY_ESCAPE)
	_ok(not drop.visible and layer.visible, "T1f Esc 第一下只收下拉、不关浮层")
	await _press(KEY_ESCAPE)
	_ok(not layer.visible, "T1f Esc 第二下关掉浮层")
	_ok(start.focus_mode == Control.FOCUS_ALL,
		"T1f 浮层关掉后入口恢复可聚焦（focus_mode=%d）" % start.focus_mode)

	# 再开一次 → 选回简体中文，逐字还原
	setb.emit_signal("pressed")
	await process_frame
	langb.emit_signal("pressed")
	await process_frame
	zhb.emit_signal("pressed")
	await process_frame
	_ok(not L10nS.l10n_is_en(), "T1f 选简体中文后切回中文")
	_ok(start.text == "开始游戏", "T1f 入口文案逐字还原（实测 %s）" % start.text)
	_ok(name_label.text == "阈限迁移", "T1f 中文名逐字还原（实测 %s）" % name_label.text)
	_ok(langb.text == "语言：简体中文 ▼", "T1f 语言行逐字还原（实测 %s）" % langb.text)
	_ok(stab.text == "设置", "T1f 浮层标题逐字还原（实测 %s）" % stab.text)

	# ── T1g 往返 3 次：内存态与落盘值始终一致 ────────────────────
	# l10n_set_lang() 只在「真的变了」时写盘；这里每次都真的换了语言，
	# 所以每一轮之后磁盘上都该是当前语言 —— 重启才记得住。
	var autoload_l10n := root.get_node_or_null("L10n")
	var rounds: Array[String] = []
	for i in 3:
		# 一轮 = 往 + 返（en → zh），走的是真按钮，不是直接改 static
		for pick in [enb, zhb]:
			langb.emit_signal("pressed")
			await process_frame
			(pick as Button).emit_signal("pressed")
			await process_frame
			var disk := _disk_lang()
			var mem_en := L10nS.l10n_is_en()
			rounds.append("%s/disk=%s" % ["en" if mem_en else "zh", disk])
			_ok((disk == "en") == mem_en,
				"T1g 第 %d 轮：内存态 %s = 落盘 %s" % [i + 1, "en" if mem_en else "zh", disk])
			if autoload_l10n != null:
				_ok(int(_node_lang_is_en(autoload_l10n)) == int(mem_en),
					"T1g 第 %d 轮：L10n.lang 与 static 一致（%s）" % [
						i + 1, "en" if mem_en else "zh"])
	print("  T1G_ROUNDS=%s" % str(rounds))
	_ok(rounds.size() == 6, "T1g 往返 3 次共 6 次切换（实测 %d 次）" % rounds.size())
	if autoload_l10n == null:
		print("  NOTE 本次用 -s 跑，/root/L10n 不存在，只验了 static 与落盘一致性")
	else:
		_ok(_node_lang_is_en(autoload_l10n) == L10nS.l10n_is_en(),
			"T1g 收尾：L10n.lang 与 static 一致")

	# ── T2 真走一遍新游戏路径 ─────────────────────────────────
	EvidenceStore.clear()
	EvidenceStore.try_collect("lu::八仙桌", "八仙桌", "1926 · 陆家", "一张八仙桌。", 1926)
	EvidenceStore.try_collect("老槐", "老槐", "1926 · 村中", "树底下有块补丁。", 1926)
	var saved := EvidenceStore.save()
	var loaded := EvidenceStore.load()
	print("  PRE_NEW_GAME save=%s load=%s count=%d file_exists=%s" % [
		str(saved), str(loaded), EvidenceStore.count(),
		str(FileAccess.file_exists(EvidenceStore.SAVE_PATH))])
	_ok(EvidenceStore.count() > 0, "T2 前置：造出的存档能读回（count=%d）" % EvidenceStore.count())

	var t2: Control = ps.instantiate()
	root.add_child(t2)
	current_scene = t2          # 让 change_scene_to_file 走真实路径（会 free 掉 t2）
	await process_frame
	await process_frame
	t2.call("start_new_game")
	var waited := 0
	while waited < 30 and (current_scene == null or current_scene.name != "Main"):
		await process_frame
		waited += 1
	print("  NEW_GAME 等主场景 %d 帧，current_scene=%s" % [
		waited, current_scene.name if current_scene != null else "null"])
	_ok(current_scene != null and current_scene.name == "Main",
		"T2 「开始游戏」真的进了主场景（res://scenes/main.tscn）")
	var exists := FileAccess.file_exists(EvidenceStore.SAVE_PATH)
	print("  POST_NEW_GAME file_exists=%s count=%d observations=%d" % [
		str(exists), EvidenceStore.count(), EvidenceStore.observation_count()])
	_ok(not exists, "T2 新游戏后 %s 不存在" % EvidenceStore.SAVE_PATH)
	_ok(EvidenceStore.count() == 0, "T2 新游戏后 EvidenceStore.count()==0")
	_ok(EvidenceStore.observation_count() == 0, "T2 新游戏后观察记录 0 条")
	var ending_gone := not FileAccess.file_exists(EndingStore.SAVE_PATH)
	_ok(ending_gone, "T2 新游戏后 %s 不存在" % EndingStore.SAVE_PATH)

	# 收尾：别在机器上留测试存档，语言回到中文
	_wipe_saves()
	L10nS.l10n_set_lang("zh")
	print("TITLE_CHECK_DONE fails=%d" % fails)
	quit(1 if fails > 0 else 0)


# ---- 工具 ------------------------------------------------------------------

## 把整页会显示的字都收进来（Label + Button 的实际文案）。
## 改文案就自动跟着变，不用在这里再抄一遍。
func _sample_texts(inst: Node) -> String:
	var out := ""
	for n in inst.find_children("*", "Label", true, false):
		out += String(n.get("text"))
	for n in inst.find_children("*", "Button", true, false):
		out += String(n.get("text"))
	# 画面上还有但不是节点文案的符号：箭头、分隔点、标题里的大字
	out += "↑↓·▼×"
	return out


## 逐个字符查字形；缺的塞进 missing（同一字只记一次）。
func _check_glyphs(font: FontFile, samples: String, tag: String, missing: Array[String]) -> void:
	var miss := 0
	for i in samples.length():
		var ch := samples[i]
		if ch == " " or ch == "\n" or ch == "\t":
			continue
		if font == null or not font.has_char(ch.unicode_at(0)):
			miss += 1
			if not missing.has(ch):
				missing.append(ch)
	print("  GLYPHS_%s 采样 %d 字，缺 %d 处" % [tag, samples.length(), miss])


## 读 user://settings.cfg 里的 ui/lang（读不到就当 zh）。
func _disk_lang() -> String:
	var cf := ConfigFile.new()
	if cf.load(L10nS.SETTINGS_PATH) != OK:
		return "<missing>"
	return String(cf.get_value("ui", "lang", "zh"))


## autoload L10n 的 lang 属性是不是 en（-s 跑的时候它可能不存在，调用方先判空）。
func _node_lang_is_en(node: Node) -> bool:
	return String(node.get("lang")) == L10nS.LANG_EN


## 删 evidence / ending 两套存档的所有回退路径（不存在的不算错）。
func _wipe_saves() -> int:
	return _remove(EvidenceStore.SAVE_CANDIDATES) + _remove(EndingStore.SAVE_CANDIDATES)


func _remove(paths: Array) -> int:
	var n := 0
	for p in paths:
		if FileAccess.file_exists(p):
			if DirAccess.remove_absolute(p) == OK:
				n += 1
	return n


func _focus_name() -> String:
	var o := root.gui_get_focus_owner()
	return o.name if o != null else "null"


## 收集整棵树里所有 Button 的文案（判断「一共几个入口」）。
func _collect_buttons(n: Node, out: Array) -> void:
	if n is Button:
		out.append((n as Button).text)
	for c in n.get_children():
		_collect_buttons(c, out)


## 收集文案等于 name 的 Button 的路径（判断某个入口是否已被删干净）。
func _collect_named_buttons(n: Node, want: String, out: Array) -> void:
	if n is Button and (n as Button).text == want:
		out.append(str(n.get_path()))
	for c in n.get_children():
		_collect_named_buttons(c, want, out)


## 按一下某个键（按下 + 抬起；焦点导航只看按下）。
func _press(code: int) -> void:
	for down in [true, false]:
		var ev := InputEventKey.new()
		ev.keycode = code
		ev.physical_keycode = code
		ev.pressed = down
		root.push_input(ev)
	await process_frame
	await process_frame


# ---- T5 截图 ---------------------------------------------------------------

func _shoot(inst: Control, title_label: Label) -> void:
	DirAccess.make_dir_recursive_absolute("res://lab/_shots")
	for i in 20:
		await process_frame
	var img := root.get_viewport().get_texture().get_image()
	if img == null:
		_ok(false, "T5 截图：viewport texture 取不到（是不是带了 --headless？）")
		return
	img.save_png(SHOT_PATH)
	print("  saved %s %s" % [SHOT_PATH, str(img.get_size())])
	_ok(img.get_size().x >= 1280 and img.get_size().y >= 720,
		"T5 截图尺寸 %s（逻辑 1280×720）" % str(img.get_size()))

	# 标题区墨量：豆腐块也会有点墨（方框），所以「有墨」只证明画了字；
	# 真正判豆腐靠上面 T1c 的 has_char（字体里没有这个字才会走 .notdef）。
	var gr := title_label.get_global_rect()
	var r := Rect2i(int(gr.position.x), int(gr.position.y),
		int(gr.size.x), int(gr.size.y))
	var ink := _ink(img, r)
	print("  T5 标题区 %s：亮像素 %d" % [str(r), ink])
	_ok(ink > 2000, "T5 标题区有实际笔画（亮像素 %d > 2000）" % ink)

	var avg := _avg(img, r)
	print("  T5 标题区平均色 r=%.2f g=%.2f b=%.2f" % [avg.r, avg.g, avg.b])
	_ok(avg.r > 0.1 or avg.g > 0.1, "T5 标题区不是全黑（r=%.2f）" % avg.r)


func _ink(img: Image, rect: Rect2i) -> int:
	var n := 0
	for x in range(maxi(rect.position.x, 0), mini(rect.position.x + rect.size.x, img.get_width())):
		for y in range(maxi(rect.position.y, 0), mini(rect.position.y + rect.size.y, img.get_height())):
			var c := img.get_pixel(x, y)
			if c.r > 0.55 and c.g > 0.5 and c.b > 0.4:
				n += 1
	return n


func _avg(img: Image, rect: Rect2i) -> Color:
	var acc := Color(0, 0, 0, 0)
	var n := 0
	for x in range(maxi(rect.position.x, 0), mini(rect.position.x + rect.size.x, img.get_width())):
		for y in range(maxi(rect.position.y, 0), mini(rect.position.y + rect.size.y, img.get_height())):
			acc += img.get_pixel(x, y)
			n += 1
	if n == 0:
		return acc
	return Color(acc.r / n, acc.g / n, acc.b / n, 1.0)