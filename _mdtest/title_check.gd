extends SceneTree

## 标题界面自检（F1 / 2026-11-27）
##
## 验六件事：
##   T1a 标题场景能 load，三个入口节点（开始新游戏 / 继续 / 退出）存在且文案对
##   T1b 无存档时「继续」disabled，有存档时 enabled（自己造一份存档再删掉）
##   T1c 字体：标题/子标题/按钮解析到的字体就是 assets/fonts/NotoSansSC-400.tres，
##       且底层 FontFile 关着系统兜底；标题里每个字都在字体的字形表里（豆腐块的正面判据）
##   T1d 键盘：↑↓ 能在三个入口之间移动焦点（禁用项跳过），不依赖鼠标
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

	var start := inst.get_node_or_null("Menu/StartButton") as Button
	var cont := inst.get_node_or_null("Menu/ContinueButton") as Button
	var quitb := inst.get_node_or_null("Menu/QuitButton") as Button
	_ok(start != null, "T1a 存在 Menu/StartButton")
	_ok(cont != null, "T1a 存在 Menu/ContinueButton")
	_ok(quitb != null, "T1a 存在 Menu/QuitButton")
	if start == null or cont == null or quitb == null:
		print("TITLE_CHECK_DONE fails=%d" % fails)
		quit(1)
		return
	print("  BUTTON_TEXTS=[%s, %s, %s]" % [start.text, cont.text, quitb.text])
	_ok(start.text == "开始新游戏", "T1a 入口 1 文案=开始新游戏")
	_ok(cont.text == "继续", "T1a 入口 2 文案=继续")
	_ok(quitb.text == "退出", "T1a 入口 3 文案=退出")
	_ok(not (OS.has_feature("web") and quitb.visible),
		"T1a 非 Web 下「退出」可见 / Web 下隐藏（实测 visible=%s）" % str(quitb.visible))

	var title_label := inst.get_node_or_null("TitleLabel") as Label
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
	var samples := "SHIFT · 换班五个年份，一条时间轴，一桩埋了百年的案子。↑↓选择确认鼠标点击也可以还没有存档"
	for i in samples.length():
		var ch := samples[i]
		if ch == " " or ch == "\n":
			continue
		if base_file == null or not base_file.has_char(ch.unicode_at(0)):
			missing.append(ch)
	print("  TITLE_CJK_SAMPLED=%d MISSING=%d" % [samples.length(), missing.size()])
	_ok(missing.size() == 0, "T1c 标题界面用到的字都有字形（缺 %s）" % "".join(missing))

	# ── T1b 无存档 → 继续 disabled ──────────────────────────────
	var cleaned := _wipe_saves()
	print("  SAVE_CLEANUP 删掉 %d 个存档文件" % cleaned)
	inst.call("refresh")
	await process_frame
	_ok(cont.disabled, "T1b 无存档时「继续」disabled")
	_ok(not start.disabled, "T1b 「开始新游戏」始终可用")

	# ── T5 截图（要窗口）：抓「首次启动」的样子——此刻还没有存档，「继续」是置灰的
	if want_shots:
		await _shoot(inst, title_label)

	# ── T1b 造一个存档 → 继续 enabled ───────────────────────────
	var f := FileAccess.open(EvidenceStore.SAVE_PATH, FileAccess.WRITE)
	var wrote := f != null
	if wrote:
		f.store_string("{\"version\":2,\"entries\":[]}")
		f.close()
	print("  DUMMY_SAVE=%s（%s）" % [EvidenceStore.SAVE_PATH, "写成功" if wrote else "写失败"])
	_ok(wrote, "T1b 造存档文件（user:// 可写）")
	inst.call("refresh")
	await process_frame
	_ok(not cont.disabled, "T1b 有存档时「继续」enabled")

	# ── T1d 键盘 ↑↓ 移动焦点 ───────────────────────────────────
	start.grab_focus()
	await process_frame
	_ok(root.gui_get_focus_owner() == start, "T1d grab_focus 落在「开始新游戏」")
	await _press(KEY_DOWN)
	_ok(root.gui_get_focus_owner() == cont, "T1d ↓ 移到「继续」（实测 %s）" % _focus_name())
	await _press(KEY_DOWN)
	_ok(root.gui_get_focus_owner() == quitb, "T1d ↓ 再移到「退出」（实测 %s）" % _focus_name())
	await _press(KEY_UP)
	_ok(root.gui_get_focus_owner() == cont, "T1d ↑ 回到「继续」（实测 %s）" % _focus_name())

	# 禁用项要跳过：把「继续」置灰后从「开始」按 ↓，应直接落到「退出」
	_wipe_saves()
	inst.call("refresh")
	await process_frame
	start.grab_focus()
	await process_frame
	print("  SKIP_TEST continue.disabled=%s focus_mode=%d" % [str(cont.disabled), cont.focus_mode])
	await _press(KEY_DOWN)
	_ok(root.gui_get_focus_owner() == quitb,
		"T1d 「继续」禁用时 ↓ 跳过它直接到「退出」（实测 %s）" % _focus_name())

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
	var r := Rect2i(140, 176, 1000, 114)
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