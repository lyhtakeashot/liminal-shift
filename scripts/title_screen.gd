extends Control

## 开始界面（F1 / 2026-11-27，F1b 收起「继续」）。
##
## 为什么要有它：`run/main_scene` 原来是 `scenes/main.tscn`，一开就进游戏；
## 而证物档案 / 归档表是落盘的（`user://evidence_archive.json` /
## `user://ending_form.json`）⇒ 上一局收的证物会带进下一局。标题界面把
## 「新一局」在入口处先清干净：
##
##   开始新游戏 → 把两套存档（内存 + user:// 文件）清干净，再进游戏
##   退出       → 关窗口（Web 上没有「关窗口」这回事 ⇒ 自动隐藏）
##
## **没有「继续」**：存档里只有证物库 / 归档表，没有可重放的进度点
## （时间轴永远从 A1 走）。一个「继续」按钮进去还是从头开始、却带着上一局的
## 证物，名字和行为对不上，比没有更糟 ⇒ 直接不提供（理由见
## docs/FEEDBACK-fixbatch1-F1.md §3）。真要做「读档续玩」得先在 main.gd 加
## `entry_frame` 恢复层，那是另一条线。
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
# 语言：走 static 入口（`-s` 单测里 autoload 全局名注册晚于编译，写 `L10n` 会挂）。
const L10nS = preload("res://scripts/l10n.gd")

# ── 文案 ────────────────────────────────────────────────────────────────
const GAME_TITLE := "SHIFT · 换班"
const GAME_SUBTITLE := "五个年份，一条时间轴，一桩埋了百年的案子。"
const HINT := "↑ ↓ 选择 · Enter 确认 · 鼠标点击也可以"
## 语言按钮：两种语言都看得懂的写法，切到英文时不会残留中文（L1 要求）。
const LANG_LABEL := "Language · 中文 / English"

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
## 内容整体由 Stack 垂直居中，这里只留年份轴的位置。
const MARGIN_X := 140.0
const AXIS_Y := 648.0

var font: Font = ThemeDB.fallback_font

@onready var title_label: Label = $Stack/TitleLabel
@onready var subtitle_label: Label = $Stack/SubtitleLabel
@onready var hint_label: Label = $Stack/HintLabel
@onready var stack: VBoxContainer = $Stack
@onready var menu: VBoxContainer = $Stack/Menu
@onready var start_button: Button = $Stack/Menu/StartButton
@onready var quit_button: Button = $Stack/Menu/QuitButton
# 语言按钮由代码创建（.tscn 不动），所以不挂 @onready。
var lang_button: Button = null


func _ready() -> void:
	# 语言按钮先建：_refresh_text() 与 _style_buttons() 都要用到它。
	_build_language_button()
	_refresh_text()

	_style_buttons()

	start_button.pressed.connect(start_new_game)
	quit_button.pressed.connect(_on_quit_pressed)
	lang_button.pressed.connect(_on_language_pressed)

	# Web 导出没有「关窗口」：这个入口直接不出现（不是置灰 —— 灰的按钮会让人以为能点）。
	quit_button.visible = not OS.has_feature("web")

	start_button.grab_focus()
	queue_redraw()


# ---- 语言 ------------------------------------------------------------------

## 语言按钮：**代码创建**，不改 .tscn、不置灰。
## 位置：「开始新游戏」之后、「退出」之前（add 到末尾再挪一次索引）。
func _build_language_button() -> void:
	lang_button = Button.new()
	lang_button.name = "LanguageButton"
	menu.add_child(lang_button)
	menu.move_child(lang_button, start_button.get_index() + 1)


## 本页全部文案（含 `_draw()` 里画的那一个「时间轴」）。
## 只改字、不重建节点 —— 切语言时玩家按着的那颗按钮不能消失。
func _refresh_text() -> void:
	title_label.text = L10nS.l10n_t(GAME_TITLE)
	subtitle_label.text = L10nS.l10n_t(GAME_SUBTITLE)
	hint_label.text = L10nS.l10n_t(HINT)
	start_button.text = L10nS.l10n_t("开始新游戏")
	quit_button.text = L10nS.l10n_t("退出")
	if lang_button != null:
		lang_button.text = L10nS.l10n_t(LANG_LABEL)
	queue_redraw()


func _on_language_pressed() -> void:
	L10nS.l10n_toggle()
	_refresh_text()
	# 焦点留在按钮上：键盘玩家再按一次 Enter 就能切回去。
	lang_button.grab_focus()


# ---- 两个入口 --------------------------------------------------------------

## 开始新游戏：清两套存档（内存 + 文件）→ 进主场景。
## 只清 EvidenceStore / EndingStore 写的那几个路径，别的一概不碰。
func start_new_game() -> void:
	wipe_progress()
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

## 两个入口的手写外观。写在脚本里而不是 .tscn 里：StyleBoxFlat 在文本场景里
## 要序列化一大串 sub_resource，改一个数就得改三处，容易漂。
func _style_buttons() -> void:
	var accent := Color(0.72, 0.63, 0.42)
	for b in [start_button, lang_button, quit_button]:
		var btn := b as Button
		btn.custom_minimum_size = Vector2(300, 48)
		# 按钮块已经在屏幕上水平居中，按钮里的文字也居中，两边才对称。
		btn.alignment = HORIZONTAL_ALIGNMENT_CENTER
		btn.add_theme_stylebox_override("normal", _box(Color(0.13, 0.14, 0.14, 0.92), Color(0.28, 0.28, 0.26, 0.55)))
		btn.add_theme_stylebox_override("hover", _box(Color(0.19, 0.20, 0.19, 0.96), accent.darkened(0.15)))
		btn.add_theme_stylebox_override("pressed", _box(Color(0.26, 0.25, 0.21, 0.96), accent))
		btn.add_theme_stylebox_override("focus", _box(Color(0.0, 0.0, 0.0, 0.0), accent))
		btn.add_theme_color_override("font_color", Color(0.86, 0.84, 0.78))
		btn.add_theme_color_override("font_hover_color", Color(0.98, 0.95, 0.86))
		btn.add_theme_color_override("font_pressed_color", Color(1.0, 0.98, 0.92))
		btn.add_theme_color_override("font_focus_color", Color(1.0, 0.96, 0.86))
		btn.add_theme_font_size_override("font_size", 24)
		# 上下键在同一个 VBox 里由 Godot 按几何自动找邻居；这里把手写邻居撤掉，
		# 避免和自动寻路打架。
		btn.focus_neighbor_top = NodePath("")
		btn.focus_neighbor_bottom = NodePath("")
		# 语言按钮要在一行里放下「中文 / English」两种写法，字号降一档才不撑破 300 宽。
		if b == lang_button:
			btn.add_theme_font_size_override("font_size", 20)


func _box(bg: Color, border: Color) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = bg
	s.border_color = border
	s.set_border_width_all(1)
	s.border_width_left = 3
	s.border_width_right = 3
	s.content_margin_left = 16.0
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
	draw_string(font, Vector2(x0 - 64.0, y - 10.0), L10nS.l10n_t("时间轴"),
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