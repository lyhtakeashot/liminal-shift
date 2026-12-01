extends Control

## 游戏内暂停 / 设置菜单（Esc）。
##
## 为什么是 Control 而不是 CanvasLayer：和 EvidenceArchive / DiaryView / EndingOutro
## 一样挂在 Main 下，靠「建得晚 → 画在上层」定层级，不动 scenes/main.tscn。
##
## 暂停语义**复用 ending_outro.gd 的 _pause_tree()**：tree.paused = true，并且只放开
## 自己暂停的树。菜单本身 process_mode = ALWAYS —— 暂停期间它还要收 Esc / 方向键。
##
## 输入的两条来源（别重复吃键）：
##   · 开菜单：main.gd 的 _process 轮询「没别的浮层开着 + Esc 边沿」→ toggle()；
##   · 关菜单：树已经暂停，main 的 _process 停了 ⇒ 只有这里 _unhandled_input 收 Esc。

const L10nS = preload("res://scripts/l10n.gd")

const TITLE_SCENE := "res://scenes/title.tscn"

# 中文字面量就是 L10n 的 key（En 表里查不到会原样回退中文，见 l10n.gd 的 l10n_t）。
const TEXT_TITLE := "暂停"
const TEXT_RESUME := "继续游戏"
const TEXT_LANG := "语言：简体中文 ▼"
const TEXT_TITLE_BTN := "返回标题"
const TEXT_QUIT := "退出游戏"
const TEXT_HINT := "↑ ↓ 选择 · Enter 确认 · Esc 继续游戏"

## 换语言后要通知外面（HUD 检视卡这类把译文缓存住了的地方）。由 main.gd 注入；
## 没注入也不报错 —— 暂停菜单自己已经重排了文字。
var on_lang_changed: Callable = Callable()

var _open := false
var _paused_tree := false      # 只放开「自己暂停的树」（同 ending_outro.gd）

var _dim: ColorRect
var _panel: PanelContainer
var _title_label: Label
var _resume_button: Button
var _lang_button: Button
var _title_button: Button
var _quit_button: Button
var _hint_label: Label


func _ready() -> void:
	name = "PauseMenu"
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	process_mode = Node.PROCESS_MODE_ALWAYS
	visible = false
	_build_ui()
	_style()
	_refresh_text()
	_refresh_quit()


# ---- 对外接口 ----------------------------------------------------------------

func is_open() -> bool:
	return _open


func open() -> void:
	if _open:
		return
	_open = true
	visible = true
	_refresh_text()
	_refresh_quit()
	_pause_tree(true)
	if _resume_button != null:
		_resume_button.grab_focus()


func close() -> void:
	if not _open:
		return
	_open = false
	visible = false
	# 焦点留在按钮上会跟着残留到世界画面（Godot 的 focus 提示会画在别的控件上）。
	var vp := get_viewport()
	if vp != null:
		vp.gui_release_focus()
	_pause_tree(false)


func toggle() -> void:
	if _open:
		close()
	else:
		open()


## 语言行：点一下就在中 / 英之间翻，立刻生效并落盘（l10n_set_lang 内部写 settings.cfg）。
func switch_lang() -> void:
	L10nS.l10n_set_lang(L10nS.LANG_ZH if L10nS.l10n_is_en() else L10nS.LANG_EN)
	_refresh_text()
	if on_lang_changed.is_valid():
		on_lang_changed.call()


func _unhandled_input(event: InputEvent) -> void:
	if not _open:
		return
	var esc := event.is_action_pressed("ui_cancel")
	if not esc and event is InputEventKey:
		var k := event as InputEventKey
		esc = k.pressed and not k.echo and k.keycode == KEY_ESCAPE
	if esc:
		close()
		accept_event()


# ---- 按钮回调 ----------------------------------------------------------------

func _go_title() -> void:
	# 先解冻，否则新场景一进来就是 paused，标题页按键全哑。
	_pause_tree(false)
	get_tree().change_scene_to_file(TITLE_SCENE)


func _quit_game() -> void:
	_pause_tree(false)
	get_tree().quit()


# ---- 暂停（与 ending_outro.gd 同一套语义）------------------------------------

func _pause_tree(on: bool) -> void:
	var tree := get_tree()
	if tree == null:
		return
	if on:
		if not tree.paused:
			tree.paused = true
			_paused_tree = true
	elif _paused_tree:
		tree.paused = false
		_paused_tree = false


func _exit_tree() -> void:
	# 兜底：菜单被 free 掉（换场景）时别把树留在暂停态。
	_pause_tree(false)


# ---- 界面 --------------------------------------------------------------------

## 手搓节点而不是 .tscn：与 title_screen.gd 同一套理由（StyleBoxFlat 写进场景要
## 序列化一大串 sub_resource，改一个数得改三处）。视觉照抄标题页的设置浮层。
func _build_ui() -> void:
	_dim = ColorRect.new()
	_dim.name = "Dim"
	_dim.color = Color(0.015, 0.02, 0.025, 0.76)
	_dim.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_dim.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(_dim)

	_panel = PanelContainer.new()
	_panel.name = "Panel"
	_panel.set_anchors_preset(Control.PRESET_CENTER_TOP)
	_panel.offset_left = -300.0
	_panel.offset_right = 300.0
	_panel.offset_top = 132.0
	_panel.offset_bottom = 560.0
	add_child(_panel)

	var body := VBoxContainer.new()
	body.name = "Body"
	body.add_theme_constant_override("separation", 12)
	_panel.add_child(body)

	_title_label = Label.new()
	_title_label.name = "TitleLabel"
	_title_label.add_theme_color_override("font_color", Color(0.949, 0.918, 0.839))
	_title_label.add_theme_font_size_override("font_size", 32)
	body.add_child(_title_label)

	var sep := HSeparator.new()
	sep.name = "Separator"
	body.add_child(sep)

	_resume_button = _make_button("ResumeButton")
	_lang_button = _make_button("LangButton")
	_title_button = _make_button("TitleButton")
	_quit_button = _make_button("QuitButton")
	body.add_child(_resume_button)
	body.add_child(_lang_button)
	body.add_child(_title_button)
	body.add_child(_quit_button)

	var filler := Control.new()
	filler.name = "Filler"
	filler.size_flags_vertical = Control.SIZE_EXPAND_FILL
	filler.mouse_filter = Control.MOUSE_FILTER_IGNORE
	body.add_child(filler)

	_hint_label = Label.new()
	_hint_label.name = "HintLabel"
	_hint_label.add_theme_color_override("font_color", Color(0.596, 0.576, 0.529))
	_hint_label.add_theme_font_size_override("font_size", 15)
	body.add_child(_hint_label)

	_resume_button.pressed.connect(close)
	_lang_button.pressed.connect(switch_lang)
	_title_button.pressed.connect(_go_title)
	_quit_button.pressed.connect(_quit_game)


func _make_button(node_name: String) -> Button:
	var b := Button.new()
	b.name = node_name
	b.custom_minimum_size = Vector2(0, 52)
	b.focus_mode = Control.FOCUS_ALL
	b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT
	# 上下键在同一个 VBox 里由 Godot 按几何自动找邻居；手写邻居会和它打架。
	b.focus_neighbor_top = NodePath("")
	b.focus_neighbor_bottom = NodePath("")
	return b


func _style() -> void:
	var accent := Color(0.74, 0.65, 0.44)
	_panel.add_theme_stylebox_override("panel", _panel_box())

	for b in [_resume_button, _lang_button, _title_button, _quit_button]:
		var btn := b as Button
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
		btn.add_theme_font_size_override("font_size", 22)


func _panel_box() -> StyleBoxFlat:
	var s := _box(Color(0.055, 0.06, 0.065, 0.97), Color(0.55, 0.47, 0.31, 0.62), 1)
	s.content_margin_left = 26.0
	s.content_margin_right = 26.0
	s.content_margin_top = 22.0
	s.content_margin_bottom = 18.0
	return s


## 与 title_screen.gd 的 _box() 同款：内容边距 18/8、圆角 2。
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


func _refresh_text() -> void:
	if _title_label == null:
		return
	_title_label.text = L10nS.l10n_t(TEXT_TITLE)
	_resume_button.text = L10nS.l10n_t(TEXT_RESUME)
	_lang_button.text = L10nS.l10n_t(TEXT_LANG)
	_title_button.text = L10nS.l10n_t(TEXT_TITLE_BTN)
	_quit_button.text = L10nS.l10n_t(TEXT_QUIT)
	_hint_label.text = L10nS.l10n_t(TEXT_HINT)


## 和标题页同口径：网页版没有真正的「退出」。
func _refresh_quit() -> void:
	if _quit_button != null:
		_quit_button.visible = not OS.has_feature("web")