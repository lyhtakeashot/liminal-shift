extends SceneTree

## 中文字体自检（B1 / 2026-11-27）
##
## 验四件事：
##   F1  assets/fonts/NotoSansSC-VF.ttf 在、>15MB；OFL.txt 在且含 "SIL Open Font License"；
##   F2  project.godot 的 gui/theme/custom_font 指向它，ResourceLoader.exists() 为真；
##   F3  字体**真的**含中文字形（不是只有拉丁）——get_supported_chars() 里能查到「中 年 村 井」；
##   F3+ 把 res://scripts、res://data、res://scenes 里所有实际用到的汉字扫一遍，逐字核对覆盖。
##
## 跑法（只跑断言，不开窗口）：
##   godot --headless --path . -s res://_mdtest/font_check.gd
## 跑法（额外开窗口截 HUD 实机图 + 字形探针，F5）：
##   godot --path . -s res://_mdtest/font_check.gd -- --shots
##
## 日志里 `Failed to open user://logs` / `Failed to read the root certificate store`
## 是沙箱噪声，不是失败。

const FONT_PATH := "res://assets/fonts/NotoSansSC-VF.ttf"
const VAR_PATH := "res://assets/fonts/NotoSansSC-400.tres"
const OFL_PATH := "res://assets/fonts/OFL.txt"
const SHOT_DIR := "res://_mdtest/font_shots"

## 任务书点名的四个字（剧情关键词：中/年/村/井）
const REQUIRED_CHARS := ["中", "年", "村", "井"]

## 扫描实际用字的目录（相对 res://）
const SCAN_DIRS := ["res://scripts", "res://data", "res://scenes"]
const SCAN_EXT := ["gd", "json", "tscn", "txt", "md"]

## "wght" 这个 OpenType 标签按大端读成 int 的值（Font.get_supported_variation_list() 里也是它）
const WGHT_TAG := 2003265652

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
	# ── F1 文件层 ──────────────────────────────────────────────
	var has_font := FileAccess.file_exists(FONT_PATH)
	_ok(has_font, "F1 字体文件存在 %s" % FONT_PATH)
	var font_size := 0
	if has_font:
		font_size = FileAccess.open(FONT_PATH, FileAccess.READ).get_length()
	print("  FONT_BYTES=%d (%.2f MiB)" % [font_size, float(font_size) / 1048576.0])
	_ok(font_size > 15 * 1024 * 1024, "F1 字体 >15MB（实测 %.2f MiB）" % (float(font_size) / 1048576.0))

	var has_ofl := FileAccess.file_exists(OFL_PATH)
	_ok(has_ofl, "F1 许可证文件存在 %s" % OFL_PATH)
	var ofl_text := ""
	if has_ofl:
		ofl_text = FileAccess.get_file_as_string(OFL_PATH)
	_ok(ofl_text.find("SIL Open Font License") >= 0, "F1 OFL.txt 含 \"SIL Open Font License\"")
	_ok(ofl_text.find("Version 1.1") >= 0, "F1 OFL.txt 是 1.1 版")
	_ok(ofl_text.find("Reserved Font Name") >= 0, "F1 OFL.txt 记了 Reserved Font Name")

	# ── F2 工程设置 ────────────────────────────────────────────
	# 全局字体是 FontVariation(wght=400) 包着那个 ttf：
	#   ① VF 的默认实例是 Thin(100)，直接挂 ttf 全 UI 发虚（lead 已定改 400）；
	#   ② allow_system_fallback 在 FontFile 上（FontVariation 没这个属性），
	#      所以走 .import 的导入参数关掉，见 assets/fonts/NotoSansSC-VF.ttf.import。
	var setting_path := str(ProjectSettings.get_setting("gui/theme/custom_font", ""))
	print("  gui/theme/custom_font=\"%s\"" % setting_path)
	_ok(setting_path == VAR_PATH, "F2 gui/theme/custom_font 指向 %s" % VAR_PATH)
	_ok(ResourceLoader.exists(VAR_PATH), "F2 ResourceLoader.exists(%s)" % VAR_PATH)

	var varf := load(VAR_PATH) as FontVariation
	_ok(varf != null, "F2 %s 是 FontVariation" % VAR_PATH)
	var base_font: Font = null
	if varf != null:
		base_font = varf.base_font
		_ok(base_font != null and base_font.resource_path == FONT_PATH,
			"F2 FontVariation.base_font 指向 %s" % FONT_PATH)
		_ok(int(varf.variation_opentype.get(WGHT_TAG, -1)) == 400,
			"F2 字重 wght=400（实测 %s）" % str(varf.variation_opentype.get(WGHT_TAG, null)))
	var base_file := base_font as FontFile
	_ok(base_file != null and not base_file.allow_system_fallback,
		"F2 底层 FontFile 已关系统兜底（allow_system_fallback=%s）" % (
			str(base_file.allow_system_fallback) if base_file != null else "null"))

	# ── F3 字体真的含中文字形 ──────────────────────────────────
	var font := load(FONT_PATH) as FontFile
	_ok(font != null, "F3 以 FontFile 加载成功")
	if font == null:
		print("FONT_CHECK_DONE fails=%d" % fails)
		quit(1)
		return

	var chars := font.get_supported_chars()
	print("  get_supported_chars() 长度=%d" % chars.length())
	var sup := {}
	for i in chars.length():
		sup[chars.unicode_at(i)] = true

	for ch in REQUIRED_CHARS:
		_ok(chars.contains(ch), "F3 get_supported_chars() 含「%s」" % ch)
		_ok(sup.has(ch.unicode_at(0)), "F3 码位表命中「%s」U+%04X" % [ch, ch.unicode_at(0)])
		_ok(font.has_char(ch.unicode_at(0)), "F3 has_char(「%s」)" % ch)

	# 只为拉丁字体的对照：没有 CJK 就说明加载错了字体
	var cjk_count := 0
	for cp in sup.keys():
		if (cp >= 0x4E00 and cp <= 0x9FFF) or (cp >= 0x3400 and cp <= 0x4DBF):
			cjk_count += 1
	print("  CJK 汉字码位数=%d" % cjk_count)
	_ok(cjk_count > 20000, "F3 CJK 码位 >20000（实测 %d）" % cjk_count)

	# 常用标点/全角符号（HUD 里「·」等）也得有，否则会掉字形
	for ch in ["·", "，", "。", "：", "—", "（", "）", "…"]:
		_ok(sup.has(ch.unicode_at(0)), "F3 全角标点「%s」有字形" % ch)
	for ch in ["A", "0", "%"]:
		_ok(sup.has(ch.unicode_at(0)), "F3 拉丁「%s」有字形" % ch)

	# ── F3+ 全项目实际用字覆盖 ─────────────────────────────────
	var used := _collect_used_cjk()
	var missing: Array[String] = []
	for cp in used.keys():
		if not sup.has(cp):
			missing.append(String.chr(cp))
	missing.sort()
	print("  PROJECT_CJK_USED=%d MISSING=%d" % [used.size(), missing.size()])
	if missing.size() > 0:
		print("  漏字（前 40 个）：%s" % "".join(missing.slice(0, 40)))
	_ok(missing.size() == 0, "F3+ 项目里用到的汉字全部被字体覆盖（用字 %d）" % used.size())

	# ── 诊断：字号/行高/字重（供 lead 判断布局影响） ─────────────
	var s20 := font.get_string_size("空间轴 · SPACE", HORIZONTAL_ALIGNMENT_LEFT, -1, 20)
	print("  METRICS height(20)=%.1f ascent=%.1f descent=%.1f" % [
		font.get_height(20), font.get_ascent(20), font.get_descent(20)])
	print("  METRICS \"空间轴 · SPACE\" @20 = %.1f x %.1f" % [s20.x, s20.y])
	print("  METRICS \"中\" @20 = %.1f（全角应≈20）" % font.get_string_size("中", HORIZONTAL_ALIGNMENT_LEFT, -1, 20).x)
	print("  FONT_NAME=%s STYLE=%s WEIGHT=%d" % [
		font.get_font_name(), font.get_font_style_name(), font.get_font_weight()])
	print("  VARIATIONS=%s" % str(font.get_supported_variation_list()))
	var fb := ThemeDB.fallback_font
	var fb_var := fb as FontVariation
	var fb_base := (fb_var.base_font if fb_var != null else fb) as FontFile
	print("  THEMEDB_FALLBACK name=%s path=%s is_variation=%s wght=%s allow_system_fallback=%s" % [
		fb.get_font_name(), fb.resource_path, str(fb_var != null),
		str(fb_var.variation_opentype.get(WGHT_TAG, null)) if fb_var != null else "-",
		str(fb_base.allow_system_fallback) if fb_base != null else "null"])
	_ok(fb.resource_path == VAR_PATH, "F2 ThemeDB.fallback_font 就是 %s（HUD 的 font 变量吃它）" % VAR_PATH)
	_ok(fb_base != null and not fb_base.allow_system_fallback,
		"F2 引擎实际使用的字体已关系统兜底")

	if want_shots:
		await _shoot(font)

	print("FONT_CHECK_DONE fails=%d" % fails)
	quit(1 if fails > 0 else 0)


## 扫 res://scripts、res://data、res://scenes 里的文本，收集所有 CJK 码位
func _collect_used_cjk() -> Dictionary:
	var used := {}
	for dir_path in SCAN_DIRS:
		_scan_dir(dir_path, used)
	return used


func _scan_dir(dir_path: String, used: Dictionary) -> void:
	var dir := DirAccess.open(dir_path)
	if dir == null:
		return
	dir.list_dir_begin()
	var name := dir.get_next()
	while name != "":
		var full := dir_path.path_join(name)
		if dir.current_is_dir():
			if not name.begins_with("."):
				_scan_dir(full, used)
		elif SCAN_EXT.has(full.get_extension()):
			var text := FileAccess.get_file_as_string(full)
			for i in text.length():
				var cp := text.unicode_at(i)
				if (cp >= 0x4E00 and cp <= 0x9FFF) or (cp >= 0x3400 and cp <= 0x4DBF):
					used[cp] = true
		name = dir.get_next()
	dir.list_dir_end()


# ── F5：开窗口截图（HUD 中文）+ 字形探针 ─────────────────────────

func _shoot(font: FontFile) -> void:
	DirAccess.make_dir_recursive_absolute(SHOT_DIR)
	await process_frame
	var scene: PackedScene = load("res://scenes/main.tscn")
	var inst := scene.instantiate()
	root.add_child(inst)
	for i in 8:
		await process_frame

	var hud := inst.get_node("HUD")
	var tl = inst.get("tl")
	var cam: Node2D = inst.get_node("CameraRig")

	# 1) A1：检视卡（标题 + 折行正文）+ 顶栏
	tl.index = 0
	tl.char_pos = Vector2(600, 500)
	inst.call("_refresh_all")
	cam.call("set_target", Vector2(600, 500))
	hud.show_hotspot({
		"title": "石井",
		"text": "井沿被绳索磨出一道深槽。村里人说，这口井比村子还老。1926 年，家家户户的早饭都要从这口井开始。",
	})
	for i in 30:
		await process_frame
	_save_shot("hud_inspect_a1")

	# 2) A1：收起检视卡 → 底部操作提示（hud._draw_hint 只在没检视卡时才画）
	hud.show_hotspot({})
	for i in 12:
		await process_frame
	_save_shot("hud_hint_a1")

	# 3) A5：换帧后中文仍在
	tl.index = 4
	tl.char_pos = Vector2(2624, 768) # 2026-11-28 v6 整体右移 10 格（原 2304）：只是取景站位
	inst.call("_refresh_all")
	cam.call("set_target", Vector2(2624, 768))
	hud.show_hotspot({
		"title": "老街相册",
		"text": "相册里夹着一张发黄的照片：磨坊还在，河湾还是弯的。2026 年，这里只剩下一条主干道。",
	})
	for i in 30:
		await process_frame
	_save_shot("hud_inspect_a5")

	# 4) 字形探针：黑底白字，96px 一格一字，逐格数墨
	var layer := CanvasLayer.new()
	layer.layer = 200
	root.add_child(layer)
	var bg := ColorRect.new()
	bg.color = Color(0, 0, 0)
	bg.position = Vector2.ZERO
	bg.size = Vector2(1280, 720)
	layer.add_child(bg)

	# 关键：FontFile.allow_system_fallback 默认是 true —— 字体缺字形时 Godot 会拿系统字体补，
	# 于是**在 Windows 上永远看不出豆腐块**，一到 Web（没有系统字体池）就整屏方格。
	# 探针必须关掉系统兜底，才是「字体自己有没有这个字」的真校验。
	var strict := FontFile.new()
	strict.data = FileAccess.get_file_as_bytes(FONT_PATH)
	strict.allow_system_fallback = false
	print("  SYSTEM_FALLBACK loaded.allow=%s strict.allow=%s" % [
		str(font.allow_system_fallback), str(strict.allow_system_fallback)])
	_ok(not strict.allow_system_fallback, "F5 探针字体已关系统兜底（只有关掉才能验出真豆腐块）")

	var cell := 96
	var x0 := 20
	var y0 := 40
	var real := Label.new()
	real.text = "中年村井"
	real.add_theme_font_override("font", strict)
	real.add_theme_font_size_override("font_size", cell)
	real.add_theme_color_override("font_color", Color(1, 1, 1))
	real.position = Vector2(x0, y0)
	real.size = Vector2(cell * 4 + 20, cell * 2)
	layer.add_child(real)
	# 对照：私用区码位（字体里没有）→ 只会画 .notdef 空心豆腐框，中心无墨
	var notdef := Label.new()
	notdef.text = "\uE123"
	notdef.add_theme_font_override("font", strict)
	notdef.add_theme_font_size_override("font_size", cell)
	notdef.add_theme_color_override("font_color", Color(1, 1, 1))
	notdef.position = Vector2(x0 + cell * 4 + 40, y0)
	notdef.size = Vector2(cell * 2, cell * 2)
	layer.add_child(notdef)
	for i in 20:
		await process_frame
	var probe_img := root.get_viewport().get_texture().get_image()
	probe_img.save_png(SHOT_DIR.path_join("glyph_probe.png"))
	print("  saved glyph_probe.png %s" % str(probe_img.get_size()))

	var ink_cells: Array[int] = []
	var sig_cells: Array[PackedInt32Array] = []
	for k in 4:
		var r := Rect2i(x0 + k * cell, y0, cell, cell + 20)
		ink_cells.append(_ink(probe_img, r))
		sig_cells.append(_sig(probe_img, r))
	var nd_rect := Rect2i(x0 + cell * 4 + 40, y0, cell, cell + 20)
	var notdef_ink := _ink(probe_img, nd_rect)
	var notdef_sig := _sig(probe_img, nd_rect)
	print("  INK 逐格墨量（中/年/村/井）=%s" % str(ink_cells))
	# 缺字形码位在 Godot 里画成「方框里写 E123」的占位符（不是空白，也不是汉字）
	print("  INK 缺字形占位符（U+E123）=墨量 %d；字体自报 has_char=%s" % [
		notdef_ink, str(strict.has_char(0xE123))])

	var ok_ink := true
	for k in 4:
		if ink_cells[k] < 300:
			ok_ink = false
	_ok(ok_ink, "F5 四个汉字都有实际笔画（每格 96px 见方墨量 ≥300），实测 %s" % str(ink_cells))

	# 结构判据：真字两两不同；占位符是同一个方框+码位数字。
	# 只看墨量总数不够（方框也有墨），要比 12x12 粗网格的墨量分布。
	var pair_min := 1 << 20
	var vs_notdef_min := 1 << 20
	for a in 4:
		for b in range(a + 1, 4):
			pair_min = mini(pair_min, _sig_diff(sig_cells[a], sig_cells[b]))
	for k in 4:
		vs_notdef_min = mini(vs_notdef_min, _sig_diff(sig_cells[k], notdef_sig))
	print("  SIG 真字两两最小差=%d 格；真字与占位符最小差=%d 格（共 144 格）" % [
		pair_min, vs_notdef_min])
	_ok(pair_min >= 10, "F5 四个字是四个不同的字形（两两网格差 ≥10，实测最小 %d）" % pair_min)
	_ok(vs_notdef_min >= 15, "F5 真字与缺字形占位符显著不同（差 ≥15，实测最小 %d）" % vs_notdef_min)

	# 5) 字重对比：20px（HUD 实际字号）wght=100 / 400 / 500
	real.queue_free()
	notdef.queue_free()
	await process_frame
	var sample := "井沿被绳索磨出一道深槽 · 1926 年 · SHIFT"
	var weights := [100, 400, 500]
	var wlabels: Array[Label] = []
	for i in weights.size():
		var fv := FontVariation.new()
		fv.base_font = font
		fv.variation_opentype = {WGHT_TAG: float(weights[i])}
		var wl := Label.new()
		wl.text = "%d  %s" % [weights[i], sample]
		wl.add_theme_font_override("font", fv)
		wl.add_theme_font_size_override("font_size", 20)
		wl.add_theme_color_override("font_color", Color(1, 1, 1))
		wl.position = Vector2(20, 40 + i * 30)
		wl.size = Vector2(1240, 26)
		layer.add_child(wl)
		wl.name = "w%d" % weights[i]
		wlabels.append(wl)
	for i in 20:
		await process_frame
	var wimg := root.get_viewport().get_texture().get_image()
	wimg.save_png(SHOT_DIR.path_join("weight_cmp.png"))
	var w_ink: Array[int] = []
	for i in weights.size():
		w_ink.append(_ink(wimg, Rect2i(20, 36 + i * 30, 1240, 26)))
	print("  WEIGHT_INK@20px wght=100/400/500 -> %s（同一句话，字重越重墨越多）" % str(w_ink))
	_ok(w_ink[1] > w_ink[0], "F5 字重可调（400 比 100 墨多：%d > %d）" % [w_ink[1], w_ink[0]])

	layer.queue_free()
	await process_frame


## 数「亮像素」：探针是黑底纯白字，r/g/b 全部 >0.5 即算一笔墨
func _ink(img: Image, rect: Rect2i) -> int:
	var n := 0
	var x1: int = min(rect.position.x + rect.size.x, img.get_width())
	var y1: int = min(rect.position.y + rect.size.y, img.get_height())
	for x in range(maxi(rect.position.x, 0), x1):
		for y in range(maxi(rect.position.y, 0), y1):
			var c := img.get_pixel(x, y)
			if c.r > 0.5 and c.g > 0.5 and c.b > 0.5:
				n += 1
	return n


## 字形指纹：把字格切成 SIG_N×SIG_N 粗网格，每格记墨量。
## 用来区分「四个不同的汉字」和「同一个缺字占位符」——只看总墨量分不出来（方框也有墨）。
const SIG_N := 12


func _sig(img: Image, rect: Rect2i) -> PackedInt32Array:
	var out := PackedInt32Array()
	out.resize(SIG_N * SIG_N)
	var bw := float(rect.size.x) / float(SIG_N)
	var bh := float(rect.size.y) / float(SIG_N)
	for by in SIG_N:
		for bx in SIG_N:
			var n := 0
			var x1: int = mini(rect.position.x + int((bx + 1) * bw), img.get_width())
			var y1: int = mini(rect.position.y + int((by + 1) * bh), img.get_height())
			for x in range(rect.position.x + int(bx * bw), x1):
				for y in range(rect.position.y + int(by * bh), y1):
					var c := img.get_pixel(x, y)
					if c.r > 0.5 and c.g > 0.5 and c.b > 0.5:
						n += 1
			out[by * SIG_N + bx] = n
	return out


## 两个指纹差多少格（每格墨量差 >3 才算「不同」，滤掉抗锯齿抖动的 1~2 个像素）
func _sig_diff(a: PackedInt32Array, b: PackedInt32Array) -> int:
	var n := 0
	for i in a.size():
		if absi(a[i] - b[i]) > 3:
			n += 1
	return n


func _save_shot(shot_name: String) -> void:
	var img := root.get_viewport().get_texture().get_image()
	img.save_png(SHOT_DIR.path_join(shot_name + ".png"))
	print("  saved %s.png %s" % [shot_name, str(img.get_size())])