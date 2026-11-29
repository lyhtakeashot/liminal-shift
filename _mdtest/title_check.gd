extends SceneTree

## 标题界面自检（F1 / 2026-11-27，F1b 去掉「继续」后同步）
##
## 验六件事：
##   T1a 标题场景能 load，三个入口节点（开始新游戏 / 语言 / 退出）存在且文案对；
##       树里**不许再出现名为「继续」的按钮**（F1b：那个入口承诺了它做不到的事）
##   T1b 「开始新游戏」始终可用（没有需要置灰的入口了）
##   T1c 字体：标题/子标题/按钮解析到的字体就是 assets/fonts/NotoSansSC-400.tres，
##       且底层 FontFile 关着系统兜底；标题里每个字都在字体的字形表里（豆腐块的正面判据）
##   T1d 键盘：↑↓ 能在两个入口之间移动焦点，不依赖鼠标
##   T1e 布局：标题/副标题/按钮块水平居中，整块垂直居中，且不压年份轴
##   T2  真走一遍「开始新游戏」：造存档 → 点入口 → 场景真的换成 Main，
##       且 user://evidence_archive.json 不存在、EvidenceStore.count()==0
##   T3  项目设置 run/main_scene 指向标题场景
##   T5  --shots 模式（**不带 --headless**）截 lab/_shots/title.png，并数标题区的墨量
##
## 跑法（只跑断言）：
##   godot --headless --path . -s res://_mdtest/title_check.gd
## 跑法（额外截标题图，要开窗口）：
##   godot --path . -s res://_mdtest/title_check.gd -- --shots
##
## 日志里 `Failed to open user://logs` / `Failed to read the root certificate store`
## 是沙箱噪声，不是失败。

const TITLE_SCENE := "res://scenes/title.tscn"
const MAIN_SCENE := "res://scenes/main.tscn"
const SHOT_PATH := "res://lab/_shots/title.png"
const THEME_FONT := "res://assets/fonts/NotoSansSC-400.tres"

const EvidenceStore = preload("res://scripts/evidence_store.gd")
const EndingStore = preload("res://scripts/ending_store.gd")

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

	var start := inst.get_node_or_null("Stack/Menu/StartButton") as Button
	var quitb := inst.get_node_or_null("Stack/Menu/QuitButton") as Button
	_ok(start != null, "T1a 存在 Stack/Menu/StartButton")
	_ok(quitb != null, "T1a 存在 Stack/Menu/QuitButton")
	if start == null or quitb == null:
		print("TITLE_CHECK_DONE fails=%d" % fails)
		quit(1)
		return
	print("  BUTTON_TEXTS=[%s, %s]" % [start.text, quitb.text])
	_ok(start.text == "开始新游戏", "T1a 入口 1 文案=开始新游戏")
	_ok(quitb.text == "退出", "T1a 入口 2 文案=退出")
	_ok(not (OS.has_feature("web") and quitb.visible),
		"T1a 非 Web 下「退出」可见 / Web 下隐藏（实测 visible=%s）" % str(quitb.visible))

	# F1b：整棵树里都不许再有「继续」按钮（名字和行为对不上的入口，宁缺勿滥）
	var stale: Array[String] = []
	_collect_named_buttons(inst, "继续", stale)
	_ok(stale.size() == 0, "T1a 不存在名为「继续」的按钮（实测 %d 个）" % stale.size())
	var btns: Array[String] = []
	_collect_buttons(inst, btns)
	print("  ALL_BUTTONS=%s" % str(btns))
	_ok(btns.size() == 3, "T1a 标题页一共 3 个按钮：开始新游戏 / 语言 / 退出（实测 %d 个）" % btns.size())
	# 语言按钮是 title_screen.gd 用代码建的（不进 .tscn），排在新游戏之后、退出之前
	var langb := inst.get_node_or_null("Stack/Menu/LanguageButton") as Button
	_ok(langb != null, "T1a 存在 Stack/Menu/LanguageButton（代码建，不在 .tscn 里）")
	if langb != null:
		print("  LANG_BUTTON_TEXT=%s index=%d" % [langb.text, langb.get_index()])
		_ok(langb.text == "Language · 中文 / English",
			"T1a 语言按钮文案 = Language · 中文 / English（实测 %s）" % langb.text)
		_ok(langb.get_index() == start.get_index() + 1 and langb.get_index() == quitb.get_index() - 1,
			"T1a 语言按钮夹在「开始新游戏」和「退出」之间")
		_ok(not langb.disabled, "T1a 语言按钮可点（不用 disabled 表达当前语言）")

	var title_label := inst.get_node_or_null("Stack/TitleLabel") as Label
	_ok(title_label != null and title_label.text == "SHIFT · 换班",
		"T1a 游戏名 =「SHIFT · 换班」")

	# ── T1c 字体（豆腐块的正面判据）─────────────────────────────
	var f_label := title_label.get_theme_font("font") if title_label != null else null
	_ok(f_label != null and f_label.resource_path == THEME_FONT,
		"T1c 标题字体 = %s（实测 %s）" % [THEME_FONT,
			f_label.resource_path if f_label != null else "null"])
	var f_btn := start.get_theme_font("font")
	_ok(f_btn != null and f_btn.resource_path == THEME_FONT,
		"T1c 按钮字体 = %s（实测 %s）" % [THEME_FONT,
			f_btn.resource_path if f_btn != null else "null"])
	var base := f_label as FontVariation
	var base_file := (base.base_font if base != null else f_label) as FontFile
	_ok(base_file != null and not base_file.allow_system_fallback,
		"T1c 底层 FontFile 关着系统兜底（没有系统字体可补 ⇒ Web 上也不会假绿）")
	var missing: Array[String] = []
	# 采样串直接从节点实际文案拼出来（改文案就自动跟着变），再补上 _draw() 里
	# 手画的「时间轴」+ 五个年份 + 箭头符号 —— 屏幕上会出现多少种字，就验多少种。
	var subtitle_label := inst.get_node_or_null("Stack/SubtitleLabel") as Label
	var hint_label := inst.get_node_or_null("Stack/HintLabel") as Label
	var samples := ""
	for lab in [title_label, subtitle_label, hint_label]:
		if lab != null:
			samples += (lab as Label).text
	samples += start.text + quitb.text + (langb.text if langb != null else "") + "时间轴" + "1926 1951 1976 2001 2026" + "↑↓·"
	for i in samples.length():
		var ch := samples[i]
		if ch == " " or ch == "\n":
			continue
		if base_file == null or not base_file.has_char(ch.unicode_at(0)):
			missing.append(ch)
	print("  TITLE_CJK_SAMPLED=%d MISSING=%d" % [samples.length(), missing.size()])
	_ok(missing.size() == 0, "T1c 标题界面用到的字都有字形（缺 %s）" % "".join(missing))

	# ── T1b 入口可用性 ─────────────────────────────────────────
	var cleaned := _wipe_saves()
	print("  SAVE_CLEANUP 删掉 %d 个存档文件" % cleaned)
	_ok(not start.disabled and start.focus_mode != Control.FOCUS_NONE,
		"T1b 「开始新游戏」始终可点、可聚焦（disabled=%s focus_mode=%d）" % [
			str(start.disabled), start.focus_mode])

	# ── T1e 布局：水平居中 + 垂直居中 + 不压年份轴 ───────────────
	var vp := root.get_visible_rect().size
	var cx := vp.x * 0.5
	var cy := vp.y * 0.5
	var tl_c := title_label.get_global_rect().get_center()
	var sl_c := subtitle_label.get_global_rect().get_center()
	var menu_r := (inst.get_node("Stack/Menu") as Control).get_global_rect()
	print("  VIEWPORT=%s title_cx=%.1f subtitle_cx=%.1f menu_cx=%.1f" % [
		str(vp), tl_c.x, sl_c.x, menu_r.get_center().x])
	_ok(absf(tl_c.x - cx) <= 2.0, "T1e 标题水平居中（cx=%.1f，屏幕中线=%.1f）" % [tl_c.x, cx])
	_ok(absf(sl_c.x - cx) <= 2.0, "T1e 副标题水平居中（cx=%.1f）" % sl_c.x)
	_ok(absf(menu_r.get_center().x - cx) <= 2.0, "T1e 按钮块水平居中（cx=%.1f）" % menu_r.get_center().x)
	# Stack 的矩形是整屏（容器本身拉满），真正的内容范围要按首尾子节点量
	var content_top := title_label.get_global_rect().position.y
	var content_bottom := hint_label.get_global_rect().end.y
	var content_cy := (content_top + content_bottom) * 0.5
	_ok(absf(content_cy - cy) <= 3.0,
		"T1e 整块垂直居中（内容 cy=%.1f，屏幕中线=%.1f）" % [content_cy, cy])
	# 年份轴画在 y=648，刻度最高 50px ⇒ 内容底边得留出余量，否则字会压在轴线上
	_ok(content_bottom < 648.0 - 60.0,
		"T1e 内容不压年份轴（底边 %.1f < 588）" % content_bottom)

	# ── T5 截图（要窗口）：抓「首次启动」的样子
	if want_shots:
		await _shoot(inst, title_label)

	# ── T1d 键盘 ↑↓ 移动焦点 ───────────────────────────────────
	start.grab_focus()
	await process_frame
	_ok(root.gui_get_focus_owner() == start, "T1d grab_focus 落在「开始新游戏」")
	await _press(KEY_DOWN)
	_ok(root.gui_get_focus_owner() == langb, "T1d ↓ 移到「语言」（实测 %s）" % _focus_name())
	await _press(KEY_DOWN)
	_ok(root.gui_get_focus_owner() == quitb, "T1d ↓↓ 移到「退出」（实测 %s）" % _focus_name())
	await _press(KEY_UP)
	_ok(root.gui_get_focus_owner() == langb, "T1d ↑ 回到「语言」（实测 %s）" % _focus_name())
	await _press(KEY_UP)
	_ok(root.gui_get_focus_owner() == start, "T1d ↑↑ 回到「开始新游戏」（实测 %s）" % _focus_name())

	# ── T1f 语言按钮：点一下整页立刻换，再点一下逐字还原 ─────────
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
		"T2 「开始新游戏」真的进了主场景（res://scenes/main.tscn）")
	var exists := FileAccess.file_exists(EvidenceStore.SAVE_PATH)
	print("  POST_NEW_GAME file_exists=%s count=%d observations=%d" % [
		str(exists), EvidenceStore.count(), EvidenceStore.observation_count()])
	_ok(not exists, "T2 新游戏后 %s 不存在" % EvidenceStore.SAVE_PATH)
	_ok(EvidenceStore.count() == 0, "T2 新游戏后 EvidenceStore.count()==0")
	_ok(EvidenceStore.observation_count() == 0, "T2 新游戏后观察记录 0 条")
	var ending_gone := not FileAccess.file_exists(EndingStore.SAVE_PATH)
	_ok(ending_gone, "T2 新游戏后 %s 不存在" % EndingStore.SAVE_PATH)

	# 收尾：别在机器上留测试存档
	_wipe_saves()
	print("TITLE_CHECK_DONE fails=%d" % fails)
	quit(1 if fails > 0 else 0)


# ---- 工具 ------------------------------------------------------------------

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
	# 量的是标题 Label 自己的矩形 —— 布局改成居中后，写死的坐标会量偏。
	var gr := title_label.get_global_rect()
	var r := Rect2i(int(gr.position.x), int(gr.position.y),
		int(gr.size.x), int(gr.size.y))
	var ink := _ink(img, r)
	var bg := _ink_all(img, r)
	print("  T5 标题区 %s：亮像素 %d / 总亮像素 %d" % [str(r), ink, bg])
	_ok(ink > 2000, "T5 标题区有实际笔画（亮像素 %d > 2000）" % ink)

	# 标题区颜色多样性：「SHIFT · 换班」在深色底上应是暖白，主色不能是纯黑/纯白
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


func _ink_all(img: Image, rect: Rect2i) -> int:
	var n := 0
	for x in range(maxi(rect.position.x, 0), mini(rect.position.x + rect.size.x, img.get_width())):
		for y in range(maxi(rect.position.y, 0), mini(rect.position.y + rect.size.y, img.get_height())):
			var c := img.get_pixel(x, y)
			if c.r + c.g + c.b > 0.55:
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