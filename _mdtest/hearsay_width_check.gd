extends SceneTree

## H10 · 字幕单行不溢出：把 frames.json 里 7 个旁听 zone 的全部台词，用**运行时真实字体**
## （`ThemeDB.fallback_font`，即 project.godot 里配的那个 Noto 400 变体）按 `hearsay.gd`
## 的字号与内宽量一遍。`draw_string` 单行不换行，超了就直接画出框外——这是 H3 改单行框后
## 唯一没被断言兜住的缺口，由子代理自己在反馈里点名。
##
## 口径必须与 `scripts/hearsay.gd` 保持一致：
##   BOX_W 520 / PAD_X 16 / FONT_SIZE 20  ⇒ 可用内宽 488
## 这三处任一处被改，本检查会先报口径不一致，再报溢出。

const BOX_W := 520.0
const PAD_X := 16.0
const FONT_SIZE := 20
const HINT_SIZE := 14

var fails := 0
var warns := 0


func _initialize() -> void:
	_check_constants()
	_check_lines()
	_check_hint()
	print("HEARSAY_WIDTH_CHECK_DONE fails=%d warns=%d" % [fails, warns])
	quit(1 if fails > 0 else 0)


func _fail(msg: String) -> void:
	fails += 1
	print("FAIL " + msg)


func _warn(msg: String) -> void:
	warns += 1
	print("WARN " + msg)


## 先确认副本常量没跟 hearsay.gd 走偏（口径漂移比溢出更隐蔽）
func _check_constants() -> void:
	var src := FileAccess.get_file_as_string("res://scripts/hearsay.gd")
	for pair in [["BOX_W", BOX_W], ["PAD_X", PAD_X]]:
		var key := String(pair[0])
		var want := float(pair[1])
		var re := RegEx.new()
		re.compile("const\\s+%s\\s*:=\\s*([0-9.]+)" % key)
		var m := re.search(src)
		if m == null:
			_fail("H10a hearsay.gd 里找不到 const %s" % key)
		elif absf(m.get_string(1).to_float() - want) > 0.001:
			_fail("H10a 口径漂移 %s: 检查本文件写 %.1f，hearsay.gd 是 %s" % [key, want, m.get_string(1)])
	var re2 := RegEx.new()
	re2.compile("const\\s+FONT_SIZE\\s*:=\\s*([0-9]+)")
	var m2 := re2.search(src)
	if m2 == null:
		_fail("H10a hearsay.gd 里找不到 const FONT_SIZE")
	elif int(m2.get_string(1)) != FONT_SIZE:
		_fail("H10a 口径漂移 FONT_SIZE: 检查本文件写 %d，hearsay.gd 是 %s" % [FONT_SIZE, m2.get_string(1)])


func _check_lines() -> void:
	var font: Font = ThemeDB.fallback_font
	if font == null:
		_fail("H10b ThemeDB.fallback_font 为空")
		return
	var inner := BOX_W - PAD_X * 2.0
	var data: Dictionary = JSON.parse_string(
		FileAccess.get_file_as_string("res://data/frames.json")) as Dictionary
	if data == null or not data.has("frames"):
		_fail("H10b data/frames.json 读不出来")
		return
	var total := 0
	var worst := 0.0
	var worst_s := ""
	var zones := 0
	for fr in data["frames"]:
		var f: Dictionary = fr
		# 旁听 zone 挂在 **frame 级** 的 "hearsay" 数组上，不在 shapes 里（shapes 里只有那块地标本身）
		if not f.has("hearsay"):
			continue
		for zn in f["hearsay"]:
			var s: Dictionary = zn
			zones += 1
			for ln in s["lines"]:
				var t := String(ln)
				total += 1
				var w: float = font.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, FONT_SIZE).x
				if w > worst:
					worst = w
					worst_s = t
				if w > inner:
					_fail("H10b 溢出 %.1fpx > %.1fpx: %s" % [w, inner, t])
	print("H10b zones=%d lines=%d worst=%.1fpx inner=%.1fpx (%.0f%%)" %
		[zones, total, worst, inner, 100.0 * worst / inner])
	if zones != 7:
		_fail("H10b 期望 7 个 zone，实得 %d" % zones)
	if total != 28:
		_fail("H10b 期望 28 行台词，实得 %d" % total)
	if worst > inner * 0.95:
		_warn("H10c 最长一句已占 %.0f%%，再加字就会溢出: %s" % [100.0 * worst / inner, worst_s])


func _check_hint() -> void:
	var font: Font = ThemeDB.fallback_font
	var hint := "▽ 空格 / 点击"
	var w: float = font.get_string_size(hint, HORIZONTAL_ALIGNMENT_LEFT, -1, HINT_SIZE).x
	if w > BOX_W - PAD_X * 2.0:
		_fail("H10d 继续提示宽 %.1fpx 超出框内宽" % w)
	print("H10d hint_w=%.1fpx" % w)