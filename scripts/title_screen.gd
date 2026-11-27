extends Control

## 开始界面（F1 / 2026-11-27）。
##
## 为什么要有它：`run/main_scene` 原来是 `scenes/main.tscn`，一开就进游戏；
## 而证物档案 / 归档表是落盘的（`user://evidence_archive.json` /
## `user://ending_form.json`）⇒ 上一局收的证物会带进下一局。标题界面把
## 「新一局」和「上一局」在入口处分清楚：
##
##   开始新游戏 → 把两套存档（内存 + user:// 文件）清干净，再进游戏
##   继续       → 不碰存档直接进游戏（时间轴本来就从头走，见 docs/FEEDBACK-fixbatch1-F1.md）
##   退出       → 关窗口（Web 上没有「关窗口」这回事 ⇒ 自动隐藏）
##
## 操作：↑↓ 选、Enter 确认、鼠标点击也行。**Esc 刻意不接**——游戏里 Esc 已有别的
## 用途（见 main.gd），标题界面抢了它会养成错误手感；这里按 Esc 什么都不发生。
##
## 字体：不另设。project.godot 的 `gui/theme/custom_font` 已经是
## `assets/fonts/NotoSansSC-400.tres`，Label / Button 继承它；`_draw()` 里的
## 年份刻度用 `ThemeDB.fallback_font`（同一个资源，font_check 已验证）。
## 刻意没用任何外部图片：背景是 `_draw()` 里画的一条渐变 + 五条年份刻度。

const MAIN_SCENE := "res://scenes/main.tscn"

const EvidenceStore = preload("res://scripts/evidence_store.gd")
const EndingStore = preload("res://scripts/ending_store.gd")

# ── 文案 ────────────────────────────────────────────────────────────────
const GAME_TITLE := "SHIFT · 换班"
const GAME_SUBTITLE := "五个年份，一条时间轴，一桩埋了百年的案子。"
const HINT := "↑ ↓ 选择 · Enter 确认 · 鼠标点击也可以"
const CONTINUE_EMPTY := "还没有存档"

# ── 背景 ────────────────────────────────────────────────────────────────
## 五个年代的刻度（与 Timeline / EndingStore.YEARS 同一组数字；这里只画，不参与逻辑）
const YEAR_TICKS: Array = [1926, 1951, 1976, 2001, 2026]
## 每帧的世界色偏（抄 main.gd 的 YEAR_TINTS，只为了让刻度有「越往后越冷」的观感）
const YEAR_TINTS: Array = [
	Color(1.12, 1.04, 0.86),
	Color(1.02, 1.00, 0.90),
	Color(0.94, 0.96, 0.86),
	Color(0.90, 0.92, 0.94),
	Color(0.98, 0.98, 1.02),
]

const BG_TOP := Color(0.06, 0.08, 0.10)
const BG_BOTTOM := Color(0.15, 0.14, 0.12)
const AXIS_COLOR := Color(0.42, 0.39, 0.32, 0.85)
const AXIS_TEXT := Color(0.60, 0.57, 0.48, 0.95)

## 标题左边距 / 年份轴高度（逻辑分辨率 1280×720，canvas_items 缩放）
const MARGIN_X := 140.0
const AXIS_Y := 648.0

var font: Font = ThemeDB.fallback_font

@onready var title_label: Label = $TitleLabel
@onready var subtitle_label: Label = $SubtitleLabel
@onready var hint_label: Label = $HintLabel
@onready var menu: VBoxContainer = $Menu
@onready var start_button: Button = $Menu/StartButton
@onready var continue_button: Button = $Menu/ContinueButton
@onready var quit_button: Button = $Menu/QuitButton


func _ready() -> void:
	title_label.text = GAME_TITLE
	subtitle_label.text = GAME_SUBTITLE
	hint_label.text = HINT
	start_button.text = "开始新游戏"
	continue_button.text = "继续"
	quit_button.text = "退出"

	_style_buttons()

	start_button.pressed.connect(start_new_game)
	continue_button.pressed.connect(continue_game)
	quit_button.pressed.connect(_on_quit_pressed)

	# Web 导出没有「关窗口」：这个入口直接不出现（不是置灰 —— 灰的按钮会让人以为能点）。
	quit_button.visible = not OS.has_feature("web")

	refresh()
	start_button.grab_focus()
	queue_redraw()


## 按存档现状刷新「继续」：没存档就置灰。**只看文件在不在**，不读内容
## （「接着上次进度」的重放没做，理由见 feedback）。
func refresh() -> void:
	var has := has_save()
	continue_button.disabled = not has
	continue_button.tooltip_text = "" if has else CONTINUE_EMPTY
	# 置灰的按钮不能还留着焦点：Godot 的焦点导航默认不跳过 disabled 的 Button，
	# 键盘用户会卡在一个按下去没反应的项上（实测：↓ 从「开始」仍会落到置灰的「继续」）。
	# 所以禁用的那一刻把 focus_mode 也收掉，恢复时再放开。
	continue_button.focus_mode = Control.FOCUS_ALL if has else Control.FOCUS_NONE
	# 当前镜头如果停在「继续」上，而它刚被置灰 ⇒ 焦点必须挪走，否则键盘像是死了。
	if not has and continue_button.has_focus():
		start_button.grab_focus()


## 有没有可继续的存档？只认证物档案（跨局带脏的就是它；归档表是结局阶段才写的）。
static func has_save() -> bool:
	for p in EvidenceStore.SAVE_CANDIDATES:
		if FileAccess.file_exists(p):
			return true
	return false


# ---- 三个入口 --------------------------------------------------------------

## 开始新游戏：清两套存档（内存 + 文件）→ 进主场景。
## 只清 EvidenceStore / EndingStore 写的那几个路径，别的一概不碰。
func start_new_game() -> void:
	wipe_progress()
	get_tree().change_scene_to_file(MAIN_SCENE)


## 继续：不碰存档，直接进游戏。
## ⚠️ 这不是「读取上次进度」—— timeline 永远从 start_frame 开始走，
##    这里能保留的只有玩家自己的证物档案（收过的卡不会丢）。
func continue_game() -> void:
	if continue_button.disabled:
		return
	get_tree().change_scene_to_file(MAIN_SCENE)


func _on_quit_pressed() -> void:
	get_tree().quit()


# ---- 清档 ------------------------------------------------------------------

## 清空两套存档。
##   EvidenceStore.clear() 只清内存，`user://evidence_archive.json` 还在
##   ⇒ 进游戏时 main.gd 的 `EvidenceStore.load()` 又会把它读回来（等于没清）。
##   所以必须连文件一起删。res:// 回退那份也删（受限环境里 save() 会落到那里）。
static func wipe_progress() -> void:
	EvidenceStore.clear()
	remove_saves(EvidenceStore.SAVE_CANDIDATES)
	# EndingStore 没有 clear()，有 reset()（它自己读档前也调 reset()）⇒ 用它 + 删文件。
	EndingStore.reset()
	remove_saves(EndingStore.SAVE_CANDIDATES)


## 删掉这批路径里真实存在的文件。返回删掉的个数（测试用）。
## 不存在的不算失败 —— 本来就没有存档时应当安静通过。
static func remove_saves(paths: Array) -> int:
	var n := 0
	for p in paths:
		if FileAccess.file_exists(p):
			if DirAccess.remove_absolute(p) == OK:
				n += 1
	return n


# ---- 样式 ------------------------------------------------------------------

## 三个入口的手写外观。写在脚本里而不是 .tscn 里：StyleBoxFlat 在文本场景里
## 要序列化一大串 sub_resource，改一个数就得改三处，容易漂。
func _style_buttons() -> void:
	var accent := Color(0.72, 0.63, 0.42)
	for b in [start_button, continue_button, quit_button]:
		var btn := b as Button
		btn.custom_minimum_size = Vector2(300, 48)
		btn.alignment = HORIZONTAL_ALIGNMENT_LEFT
		btn.add_theme_stylebox_override("normal", _box(Color(0.13, 0.14, 0.14, 0.92), Color(0.28, 0.28, 0.26, 0.55)))
		btn.add_theme_stylebox_override("hover", _box(Color(0.19, 0.20, 0.19, 0.96), accent.darkened(0.15)))
		btn.add_theme_stylebox_override("pressed", _box(Color(0.26, 0.25, 0.21, 0.96), accent))
		btn.add_theme_stylebox_override("focus", _box(Color(0.0, 0.0, 0.0, 0.0), accent))
		btn.add_theme_stylebox_override("disabled", _box(Color(0.09, 0.09, 0.09, 0.72), Color(0.22, 0.22, 0.21, 0.35)))
		btn.add_theme_color_override("font_color", Color(0.86, 0.84, 0.78))
		btn.add_theme_color_override("font_hover_color", Color(0.98, 0.95, 0.86))
		btn.add_theme_color_override("font_pressed_color", Color(1.0, 0.98, 0.92))
		btn.add_theme_color_override("font_focus_color", Color(1.0, 0.96, 0.86))
		btn.add_theme_color_override("font_disabled_color", Color(0.38, 0.37, 0.34))
		btn.add_theme_font_size_override("font_size", 24)
		# 上下键在同一个 VBox 里由 Godot 按几何自动找邻居（禁用项自动跳过）；
		# 这里把手写邻居撤掉，避免和自动寻路打架。
		btn.focus_neighbor_top = NodePath("")
		btn.focus_neighbor_bottom = NodePath("")


func _box(bg: Color, border: Color) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = bg
	s.border_color = border
	s.set_border_width_all(1)
	s.border_width_left = 3
	s.content_margin_left = 20.0
	s.content_margin_right = 16.0
	s.content_margin_top = 8.0
	s.content_margin_bottom = 8.0
	return s


# ---- 背景 ------------------------------------------------------------------

## 深色渐变 + 一条年份轴。刻意手画：不引外部图片，也就没有「资源没导进包」的风险。
func _draw() -> void:
	var w := size.x
	var h := size.y
	if w <= 0.0 or h <= 0.0:
		return

	# 渐变：24 段色带（每段一条 draw_rect，够平滑且不必造 GradientTexture）
	var steps := 24
	for i in steps:
		var t := float(i) / float(steps - 1)
		draw_rect(Rect2(0.0, h * float(i) / float(steps), w, h / float(steps) + 1.0),
			BG_TOP.lerp(BG_BOTTOM, t))

	# 年份轴：一条横线 + 五根刻度。等距不按年份 —— 这是「五个时代」的隐喻，不是比例尺。
	var y := AXIS_Y
	var x0 := MARGIN_X
	var x1 := w - MARGIN_X
	draw_line(Vector2(x0, y), Vector2(x1, y), AXIS_COLOR, 2.0)
	draw_string(font, Vector2(x0 - 64.0, y - 10.0), "时间轴",
		HORIZONTAL_ALIGNMENT_LEFT, -1.0, 16, AXIS_TEXT)

	var n := YEAR_TICKS.size()
	for i in n:
		var x := x0 + (x1 - x0) * (float(i) / float(n - 1))
		var tint: Color = YEAR_TINTS[i]
		# 越往后的刻度越高一点点：让五个年份在静态图里也有「往前走」的方向感。
		var tall := 18.0 + 8.0 * float(i)
		draw_line(Vector2(x, y), Vector2(x, y - tall), tint, 2.0)
		draw_circle(Vector2(x, y), 4.0, tint)
		draw_string(font, Vector2(x - 28.0, y + 26.0), str(YEAR_TICKS[i]),
			HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18, AXIS_TEXT)