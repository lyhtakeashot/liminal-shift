extends Control

## 开始界面（2026-11-29 重做：封面美术 + 设置浮层 + 语言下拉）。
##
## 为什么要有它：`run/main_scene` 是指向这里的，一开就停在这一页；
## 而证物档案 / 归档表是落盘的（`user://evidence_archive.json` /
## `user://ending_form.json`）⇒ 上一局收的证物会带进下一局。标题界面把
## 「新一局」在入口处先清干净：
##
##   开始游戏 → 把两套存档（内存 + user:// 文件）清干净，再进游戏
##   设置     → 打开同场景内的浮层（语言在这里切）
##   退出     → 关窗口（Web 上没有「关窗口」这回事 ⇒ 自动隐藏）
##
## **没有「继续」**：存档里只有证物库 / 归档表，没有可重放的进度点
## （时间轴永远从 A1 走）。一个「继续」按钮进去还是从头开始、却带着上一局的
## 证物，名字和行为对不上，比没有更糟 ⇒ 直接不提供（理由见
## docs/FEEDBACK-fixbatch1-F1.md §3）。
##
## 美术：`assets/art/cover_plain_1260x1000.png`（无字版封面，左右分屏的老槐）
## 在 .tscn 里用 TextureRect 等比铺满（STRETCH_KEEP_ASPECT_COVERED，裁切不留黑边），
## 上下各压一层 GradientTexture2D 暗渐变 —— 顶部压住天空的亮部保住标题可读，
## 底部往上压黑，把三个按钮从画面里「托」出来。除了这张封面没有任何外部美术。
##
## 字体：不另设。project.godot 的 `gui/theme/custom_font` 是
## `assets/fonts/NotoSansSC-400.tres`；这里唯一的例外是标题「SHIFT」用了一个
## **同一个 FontFile**（NotoSansSC-VF.ttf）派生的 FontVariation，只加了字距
## （spacing_glyph），不引入新字体。
##
## 操作：↑↓ 选、Enter 确认、鼠标点击也行；设置浮层里 Esc 返回。
## **标题页的 Esc 仍然不接**——游戏里 Esc 已有别的用途（见 main.gd），标题界面
## 抢了它会养成错误手感；Esc 只在浮层打开时用来关浮层。

const MAIN_SCENE := "res://scenes/main.tscn"

const EvidenceStore = preload("res://scripts/evidence_store.gd")
const EndingStore = preload("res://scripts/ending_store.gd")
# 语言：走 static 入口（`-s` 单测里 autoload 全局名注册晚于编译，写 `L10n` 会挂）。
const L10nS = preload("res://scripts/l10n.gd")

# ── 文案（全部走 L10nS.l10n_t，键就是这里的整串原文）──────────────────────
const GAME_TITLE := "SHIFT · 阈限迁移"
## 标题拆成两行：「SHIFT」大字 + 中文名小字（封面草稿的排法）。
const TITLE_MAIN := "SHIFT"
const TITLE_NAME := "阈限迁移"
const GAME_SUBTITLE := "五个年份，一条时间轴，一桩埋了百年的案子。"
const HINT := "↑ ↓ 选择 · Enter 确认 · 鼠标点击也可以"

const MENU_START := "开始游戏"
const MENU_SETTINGS := "设置"
const MENU_QUIT := "退出"

## 设置浮层。语言行就是用户要的那一条：中文态 `语言：简体中文 ▼`，
## 英文态 `Language: English ▼`（英文只用 ASCII 标点，L2c 门禁要求）。
## 「▼」不是「▾」：项目字体 NotoSansSC 没有 U+25BE，只有 U+25BC（探针实测），
## 用 ▾ 会画成豆腐块。
const SETTINGS_TITLE := "设置"
const LANG_LABEL := "语言：简体中文 ▼"
const LANG_OPT_ZH := "简体中文"
const LANG_OPT_EN := "English"
const SETTINGS_HINT := "↑ ↓ 选择 · Enter 确认 · Esc 返回"
const BACK := "返回"

## 标题名字号：英文 `LIMINAL SHIFT` 比四个汉字长，字号降一档才不压到副标题。
const NAME_SIZE_ZH := 36
const NAME_SIZE_EN := 26

var dropdown_open := false

@onready var title_label: Label = $Header/TitleLabel
@onready var name_label: Label = $Header/NameLabel
@onready var subtitle_label: Label = $Header/SubtitleLabel
@onready var hint_label: Label = $HintLabel
@onready var menu: VBoxContainer = $Menu
@onready var start_button: Button = $Menu/StartButton
@onready var settings_button: Button = $Menu/SettingsButton
@onready var quit_button: Button = $Menu/QuitButton
@onready var settings_layer: Control = $SettingsLayer
@onready var panel: PanelContainer = $SettingsLayer/Panel
@onready var settings_title: Label = $SettingsLayer/Panel/Margin/Body/HeadRow/SettingsTitle
@onready var lang_button: Button = $SettingsLayer/Panel/Margin/Body/LangButton
@onready var dropdown: PanelContainer = $SettingsLayer/Panel/Margin/Body/Dropdown
@onready var zh_button: Button = $SettingsLayer/Panel/Margin/Body/Dropdown/DropdownBox/ZhButton
@onready var en_button: Button = $SettingsLayer/Panel/Margin/Body/Dropdown/DropdownBox/EnButton
@onready var settings_hint: Label = $SettingsLayer/Panel/Margin/Body/SettingsHint
@onready var back_button: Button = $SettingsLayer/Panel/Margin/Body/FootRow/BackButton


func _ready() -> void:
	_refresh_text()
	_style()

	start_button.pressed.connect(start_new_game)
	settings_button.pressed.connect(open_settings)
	quit_button.pressed.connect(_on_quit_pressed)
	lang_button.pressed.connect(_on_lang_pressed)
	zh_button.pressed.connect(_on_pick_lang.bind(L10nS.LANG_ZH))
	en_button.pressed.connect(_on_pick_lang.bind(L10nS.LANG_EN))
	back_button.pressed.connect(close_settings)

	settings_layer.visible = false
	dropdown.visible = false
	dropdown_open = false

	# Web 导出没有「关窗口」：这个入口直接不出现（不是置灰 —— 灰的按钮会让人以为能点）。
	quit_button.visible = not OS.has_feature("web")

	start_button.grab_focus()


# ---- 文案 ------------------------------------------------------------------

## 本页全部文案。只改字、不重建节点 —— 切语言时玩家按着的那颗按钮不能消失。
func _refresh_text() -> void:
	var en := L10nS.l10n_is_en()
	title_label.text = TITLE_MAIN
	name_label.text = L10nS.l10n_t(TITLE_NAME)
	# 英文名更长：字号跟着语言走（同一个字体，只改大小）。
	name_label.add_theme_font_size_override("font_size",
		NAME_SIZE_EN if en else NAME_SIZE_ZH)
	subtitle_label.text = L10nS.l10n_t(GAME_SUBTITLE)
	hint_label.text = L10nS.l10n_t(HINT)

	start_button.text = L10nS.l10n_t(MENU_START)
	settings_button.text = L10nS.l10n_t(MENU_SETTINGS)
	quit_button.text = L10nS.l10n_t(MENU_QUIT)

	settings_title.text = L10nS.l10n_t(SETTINGS_TITLE)
	lang_button.text = L10nS.l10n_t(LANG_LABEL)
	zh_button.text = L10nS.l10n_t(LANG_OPT_ZH)
	en_button.text = L10nS.l10n_t(LANG_OPT_EN)
	settings_hint.text = L10nS.l10n_t(SETTINGS_HINT)
	back_button.text = L10nS.l10n_t(BACK)


# ---- 设置浮层 --------------------------------------------------------------

func open_settings() -> void:
	if settings_layer.visible:
		return
	settings_layer.visible = true
	_close_dropdown()
	_set_title_focus(false)
	lang_button.grab_focus()


func close_settings() -> void:
	_close_dropdown()
	settings_layer.visible = false
	_set_title_focus(true)
	settings_button.grab_focus()


func _on_lang_pressed() -> void:
	if dropdown_open:
		_close_dropdown()
		lang_button.grab_focus()
	else:
		_open_dropdown()


func _open_dropdown() -> void:
	dropdown.visible = true
	dropdown_open = true
	# 焦点落在「当前语言」那一项：键盘玩家再按 Enter 就是「保持」，↓ 才是换。
	var cur := en_button if L10nS.l10n_is_en() else zh_button
	cur.grab_focus()


func _close_dropdown() -> void:
	dropdown.visible = false
	dropdown_open = false


## 选中一项语言：先收下拉、再切、再整页刷新，最后把焦点还给语言行。
## l10n_set_lang() 内部就是「变了才写 user://settings.cfg」，所以重启记得住。
func _on_pick_lang(code: String) -> void:
	_close_dropdown()
	L10nS.l10n_set_lang(code)
	_refresh_text()
	lang_button.grab_focus()


## 浮层开着时，底下的三个入口不能再用方向键选中（键盘焦点会穿到背后去）。
func _set_title_focus(on: bool) -> void:
	var mode := Control.FOCUS_ALL if on else Control.FOCUS_NONE
	for b in [start_button, settings_button, quit_button]:
		(b as Button).focus_mode = mode


func _unhandled_input(event: InputEvent) -> void:
	if not event.is_action_pressed("ui_cancel"):
		return
	if dropdown_open:
		_close_dropdown()
		lang_button.grab_focus()
		accept_event()
	elif settings_layer.visible:
		close_settings()
		accept_event()


# ---- 两个入口 --------------------------------------------------------------

## 开始游戏：清两套存档（内存 + 文件）→ 进主场景。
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
##
## 为什么 `res://` 那条要额外处理：导出包里 `res://` 是 pck 内部、不可写，
## 但受限环境（沙箱 / 家目录只读）下 `save()` 会回退到 `res://`，Godot 在
## 「嵌入 pck」的导出里会把这次写入落到**exe 所在目录**。那个文件既不在 pck 里、
## 也不在 user:// 里，`DirAccess.remove_absolute("res://...")` 删不到它 ⇒
## 重开游戏/重新打包后旧证物还在。所以对 `res://` 开头的路径，额外再按
## exe 目录算一遍真实路径。
static func remove_saves(paths: Array) -> int:
	var n := 0
	for p in paths:
		for real in _real_paths(String(p)):
			if FileAccess.file_exists(real) and DirAccess.remove_absolute(real) == OK:
				n += 1
	return n


## 一条存档路径 → 可能要删的真实路径列表。
## `res://x` ⇒ [res://x, <exe 目录>/x]；其余原样。
static func _real_paths(p: String) -> Array:
	var out: Array = [p]
	if p.begins_with("res://"):
		var exe_dir := OS.get_executable_path().get_base_dir()
		if exe_dir != "":
			var beside := exe_dir.path_join(p.trim_prefix("res://"))
			if beside != p:
				out.append(beside)
	return out


# ---- 样式 ------------------------------------------------------------------

## 手写外观，不写进 .tscn：StyleBoxFlat 在文本场景里要序列化一大串 sub_resource，
## 改一个数就得改三处，容易漂。这里按「标题入口 / 浮层控件 / 下拉项」三档给。
func _style() -> void:
	var accent := Color(0.74, 0.65, 0.44)
	for b in [start_button, settings_button, quit_button]:
		var btn := b as Button
		btn.custom_minimum_size = Vector2(340, 54)
		# 按钮块已经在屏幕上水平居中，按钮里的文字也居中，两边才对称。
		btn.alignment = HORIZONTAL_ALIGNMENT_CENTER
		btn.add_theme_stylebox_override("normal",
			_box(Color(0.075, 0.08, 0.085, 0.84), Color(0.55, 0.47, 0.31, 0.42), 1))
		btn.add_theme_stylebox_override("hover",
			_box(Color(0.135, 0.135, 0.128, 0.94), accent.darkened(0.1), 2))
		btn.add_theme_stylebox_override("pressed",
			_box(Color(0.22, 0.2, 0.155, 0.96), accent, 2))
		btn.add_theme_stylebox_override("focus",
			_box(Color(0.0, 0.0, 0.0, 0.0), accent, 2))
		btn.add_theme_color_override("font_color", Color(0.878, 0.855, 0.79))
		btn.add_theme_color_override("font_hover_color", Color(0.99, 0.96, 0.87))
		btn.add_theme_color_override("font_pressed_color", Color(1.0, 0.98, 0.92))
		btn.add_theme_color_override("font_focus_color", Color(1.0, 0.96, 0.86))
		btn.add_theme_font_size_override("font_size", 24)
		# 上下键在同一个 VBox 里由 Godot 按几何自动找邻居；把手写邻居撤掉，
		# 避免和自动寻路打架。
		btn.focus_neighbor_top = NodePath("")
		btn.focus_neighbor_bottom = NodePath("")

	for b in [lang_button, zh_button, en_button, back_button]:
		var sb := b as Button
		sb.add_theme_stylebox_override("normal",
			_box(Color(0.115, 0.12, 0.125, 0.9), Color(0.33, 0.31, 0.26, 0.55), 1))
		sb.add_theme_stylebox_override("hover",
			_box(Color(0.175, 0.175, 0.165, 0.97), accent.darkened(0.1), 1))
		sb.add_theme_stylebox_override("pressed",
			_box(Color(0.25, 0.23, 0.18, 0.98), accent, 1))
		sb.add_theme_stylebox_override("focus",
			_box(Color(0.0, 0.0, 0.0, 0.0), accent, 1))
		sb.add_theme_color_override("font_color", Color(0.847, 0.827, 0.776))
		sb.add_theme_color_override("font_hover_color", Color(0.99, 0.96, 0.87))
		sb.add_theme_color_override("font_pressed_color", Color(1.0, 0.98, 0.92))
		sb.add_theme_color_override("font_focus_color", Color(1.0, 0.96, 0.86))
		sb.add_theme_font_size_override("font_size", 20)
		sb.alignment = HORIZONTAL_ALIGNMENT_LEFT


func _box(bg: Color, border: Color, border_w: int) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = bg
	s.border_color = border
	s.set_border_width_all(border_w)
	s.content_margin_left = 18.0
	s.content_margin_right = 18.0
	s.content_margin_top = 8.0
	s.content_margin_bottom = 8.0
	s.corner_radius_top_left = 2
	s.corner_radius_top_right = 2
	s.corner_radius_bottom_left = 2
	s.corner_radius_bottom_right = 2
	return s