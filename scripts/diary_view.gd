extends Control

## L16 · 双本对照界面（假本 | 真本 并排）。
##
## ⚠️ 2026-11-27（F2）起**有两种模式**：
##   · 双本（A3 1976 起，真本从暗龛出土之后）：左右各一本，一起翻页对照；
##   · 单页（A1 1926 / A2 1951，`docs/story.md:348-357` §5.6：这两帧真本还在沈万山
##     身上、磨坊柜上只有假本）：左页假本，右页一页空白 + 「原稿缺损」，
##     绝不伪造真本内容。判定口径只有一条——`show_pair(fake, "")` 就是单页。
##
## 布局照 `_mdtest/render3.gd` 的实验结论，但**不用「水平容器 + 面板容器」那种拼法**：
## 两个 DiaryPage 手动摆位（任务书 §3.4）—— 容器会把纸页拉伸/留白，实测量出来的
## 字号线高就不对了，纸页尺寸必须是我们自己给的定值。
##
## 本文件只负责「摆两张纸 + 背景 + 翻页 + 关闭」，正文怎么画全在 `diary_page.gd`。
##
## 交互（2026-11-26 定）：
##   · 翻页：纸页页脚上两个箭头（点一下翻一页，仿 Minecraft 的书）+ 键盘 ← → / ↑ ↓
##   · 合书：E 或 Esc —— E 与「在世界里打开」用的是同一个键，开合对称
##   · 滚轮：上下各翻一页（鼠标习惯，不是滚动条；纸上没有滚动条了）

const DiaryPage = preload("res://scripts/diary_page.gd")
const DiaryMarkup = preload("res://scripts/diary_markup.gd")
const DiaryTexts = preload("res://scripts/diary_texts.gd")
const EvidenceStore = preload("res://scripts/evidence_store.gd")
# 语言：走 static 入口（`-s` 单测里 autoload 全局名注册晚于编译）
const L10nS = preload("res://scripts/l10n.gd")

## —— 版式（照 _mdtest/render3.gd:36-44 的比例，按 1280×720 重算）——
const PAGE_W := 470.0     # 单页宽
const PAGE_H := 648.0     # 单页高
const GAP := 18.0         # 页间距（render3.gd:44 的 separation）
const HINT_H := 22.0      # 底部提示条预留

const BG_COL := Color("#efe6d0")      # 整页压暗底（render3.gd:36-39）
const HINT_COL := Color("#6a5a48")
const HINT_FS := 12
const HINT := "← → 翻页        E / Esc 合上"

## 合上书本时通知外面（主流程用它把 HUD 放回来）
signal closed

var font: Font = ThemeDB.fallback_font

## 界面是否展开（接线方只读这个，别自己再存一份状态）
## 当前翻开的书是哪一本（`book()` 的 id）。collect_copy 用它决定入档哪张卡。
var _book_key := "mill"


var open := false

var bg: ColorRect
var left_frame: Control
var right_frame: Control
## 这两页要用动态访问（page.goto_page / page.hit_arrow），故意不写 static 类型
var left_page = null
var right_page = null

var _fake_raw := ""
var _raw_raw := ""
var _left_title := "假本 · 誊清"
var _right_title := "真本 · 原稿"

## 单页模式（右页没有原稿可对照）。只由 `show_pair()` 按「右页原文是否为空」决定，
## 别处不许直接改它 —— 一份状态只留一个入口。
var _single := false

## 合上动作发生在哪一帧：主流程用 just_closed() 避免「E 关掉又立刻被 E 打开」
var _close_frame := -1

## 证物档案界面（可选）：给了就在入档时闪一下「已收集」。不塞自己的依赖，接线方决定。
var archive_hook: Object = null


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_build()
	var pair := DiaryTexts.mill_pair()
	show_pair(String(pair.fake), String(pair.raw),
		String(pair.left_title), String(pair.right_title))
	visible = false
	resized.connect(_layout)
	_layout()


func _build() -> void:
	bg = ColorRect.new()
	bg.color = BG_COL
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(bg)
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)

	left_frame = _make_frame()
	right_frame = _make_frame()
	left_page = _make_page(left_frame)
	right_page = _make_page(right_frame)


func _make_frame() -> Control:
	var f := Control.new()
	f.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(f)
	return f


func _make_page(frame: Control):
	var p: Control = DiaryPage.new()
	frame.add_child(p)
	# 纸页填满它自己的框（框的尺寸由 _layout 给），不能自己去抢全屏
	p.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	return p


## 摆两张纸。屏幕尺寸变了要重摆（resized 会调）。
func _layout() -> void:
	var sw: float = size.x if size.x > 1.0 else 1280.0
	var sh: float = size.y if size.y > 1.0 else 720.0
	var total := PAGE_W * 2.0 + GAP
	var x0 := roundf((sw - total) * 0.5)
	var y0 := roundf(maxf(8.0, (sh - PAGE_H - HINT_H) * 0.5))
	left_frame.position = Vector2(x0, y0)
	left_frame.size = Vector2(PAGE_W, PAGE_H)
	right_frame.position = Vector2(x0 + PAGE_W + GAP, y0)
	right_frame.size = Vector2(PAGE_W, PAGE_H)


# ---- 对外接口（接线方只用这几个）----------------------------------------

## 灌内容：左页原稿（假本，无标记）/ 右页原稿（真本，带 {{}} 标记）。
## 标题不传就沿用上一次的（默认「假本 · 誊清」「真本 · 原稿」）。
## **右页原文给了空串 ⇒ 进单页模式**（那一代柜上没有原稿可对照，见文件头注）。
func show_pair(fake_raw: String, raw_raw: String,
		left_title: String = "", right_title: String = "") -> void:
	_fake_raw = fake_raw
	_raw_raw = raw_raw
	_single = raw_raw.strip_edges() == ""
	if left_title != "":
		_left_title = left_title
	if right_title != "":
		_right_title = right_title
	if left_page == null:
		return
	# 翻译发生在**渲染前这一步**：原文 `_fake_raw/_raw_raw` 保持中文不动
	# （切回中文要逐字不差地还原），`{{旧|新}}` 标记在 t_block 里原样穿过。
	left_page.set_page(L10nS.l10n_t(_left_title), false,
			DiaryMarkup.parse(L10nS.l10n_block(_fake_raw), false))
	if _single:
		# 空白页：不灌任何段（DiaryPage 自己会吐一张「1 / 1」的空纸）
		right_page.set_page(L10nS.l10n_t(_right_title), true, [])
	else:
		right_page.set_page(L10nS.l10n_t(_right_title), true,
				DiaryMarkup.parse(L10nS.l10n_block(_raw_raw), true))


## 界面上摊开的纸张数：单页 1（只有假本），双本 2。
## ⚠️ 别和 `DiaryPage.page_count()`（一叠纸翻几页）混用：那是纸内的分页数。
func page_count() -> int:
	return 1 if _single else 2


## 当前是不是单页模式（接线方 / 测试只读，别自己再算一遍）。
func is_single() -> bool:
	return _single


func is_open() -> bool:
	return open


func open_view() -> void:
	open = true
	left_page.goto_page(0)
	right_page.goto_page(0)
	visible = true
	queue_redraw()


func close_view() -> void:
	if not open:
		return
	open = false
	visible = false
	_close_frame = Engine.get_process_frames()
	closed.emit()


## 这一帧刚刚合上书（E 键在 _input 里合上，主流程的 E 轮询会晚一帧看到）。
## 没有这道闸，按一次 E 会「合上 → 又打开」。
func just_closed() -> bool:
	return _close_frame == Engine.get_process_frames()


func toggle() -> void:
	if open:
		close_view()
	else:
		open_view()


## 翻开脚下那本书。世界数据（时间轴）由调用方给：正常游戏是 `main.gd` 的 tl，
## 单测给 Timeline 或替身 —— 本文件不自己去摸世界。
##
## 这是「书 id → 内容」的唯一分流点（F2）：热点里的 `"diary"` 值交给
## `DiaryTexts.book()`，认不出的 id 一律不开（返回 false，调用方接着走检视）。
## 判定顺序与 `main.gd` 的 E 键优先级一致：旁听优先 → 书 → 检视。
func try_open_at(tl) -> bool:
	if open or tl == null:
		return false
	var book_id := _book_id_at(tl)
	if book_id == "":
		return false
	var pair := DiaryTexts.book(book_id)
	if pair.is_empty():
		return false
	# 旁听范围内的 E 归旁听（`main.gd:279` 同一条优先级），别把书抢开
	var main := get_parent()
	if main != null:
		var heard = main.get("hearsay")
		if heard != null and (bool(heard.call("is_open")) or bool(heard.call("wants_interact"))):
			return false
	var f = tl.current()
	_book_key = book_id
	show_pair(String(pair.fake), String(pair.raw),
		String(pair.left_title), String(pair.right_title))
	# 「获取的时候复刻一份」：翻开这一刻就入档（同一年代只入一次，收的是看得见的那本）
	collect_copy(int(f.year))
	open_view()
	_play_toggle()
	return true


## 脚下那一格如果是书，返回它的 book id；不是就返回空串。
func _book_id_at(tl) -> String:
	if tl == null:
		return ""
	var f = tl.current()
	if f == null:
		return ""
	var h: Dictionary = f.hotspot_at(tl.char_pos)
	return String(h.get("diary", ""))


## 翻书音效。`main.gd` 那边是 `Aud.play("ui_toggle")`；这里**不写 autoload 全局名**
## （`-s` 单测 preload 本文件时 autoload 还没注册，会编译不过，见 `timeline.gd:41-44`
## 与 `hearsay.gd` 的同款注），按节点路径找，找不到就静默。
func _play_toggle() -> void:
	var aud := get_node_or_null("/root/Aud")
	if aud != null and aud.has_method("play"):
		aud.call("play", "ui_toggle")


## 关闭态按 E：翻开脚下那本书。
##
## 为什么这条路在视图里：`scripts/main.gd:169` 的门禁写死 `!= "mill" → return false`，
## 而 F2 把 A1/A2 的数据改成了 `"mill_fake"`（那两帧柜上只有假本）——main.gd 不在
## 本次白名单里，所以非 "mill" 的书由这里兜底打开。**"mill" 仍旧走 main.gd 原路**
## （不在这里重复一份），这样 A3 的行为一个字都没变。
## 输入事件先于 _process 分发：书在这里打开后，main.gd 的 _process 会看到
## `diary.is_open()` 而在停世界那一条提前 return，所以不会「开了又被 _do_inspect 顶掉」。
func _try_open_from_world(event: InputEvent) -> void:
	if not (event is InputEventKey):
		return
	var k := event as InputEventKey
	if not k.pressed or k.echo:
		return
	var code := k.keycode if k.keycode != 0 else k.physical_keycode
	if code != KEY_E:
		return
	var main := get_parent()
	if main == null:
		return
	var tl = main.get("tl")
	if tl == null:
		return
	var book_id := _book_id_at(tl)
	if book_id == "" or book_id == "mill":
		return
	if try_open_at(tl):
		get_viewport().set_input_as_handled()


## 把这本书按证物入档（"复刻一份在背包里"）：返回 EvidenceStore.RESULT_*。
## 档案里是一张「书」卡；正文不进档案（档案是清单 + 摘要），全文仍只在 DiaryTexts 里。
## 举证环节（对质时把书呈上）还没做，等那条线自己按 key 取这本书。
## ⚠️ F2：只收**当前看得见的那本** —— 单页模式收假本的摘要，双本模式收两本对照的摘要。
##    key 都是「《水簿》」（同一件物件），所以档案里始终只有一张卡，按年代追加观察。
func collect_copy(year: int) -> int:
	var e := DiaryTexts.evidence_for(_book_key, year, _single)
	var res := EvidenceStore.try_collect(String(e.key), String(e.name),
		String(e.source), String(e.text), int(e.year))
	if res != EvidenceStore.RESULT_DUPLICATE:
		EvidenceStore.save()
		if archive_hook != null and archive_hook.has_method("flash_collected"):
			archive_hook.call("flash_collected", String(e.name), res == EvidenceStore.RESULT_NEW_CARD)
	return res


# ---- 翻页 ----------------------------------------------------------------

## 两本一起翻（对照阅读：左页看到的和右页永远是同一处上下文）。
## 单页模式右页只有一页空白，**不跟着翻**（否则会翻到「2 / 1」这种鬼页）。
func turn(delta: int) -> void:
	if delta == 0:
		return
	left_page.goto_page(int(left_page.page_index()) + delta)
	if not _single:
		right_page.goto_page(int(right_page.page_index()) + delta)
	queue_redraw()


func page_text() -> String:
	return "%s    %s" % [String(left_page.page_text()), String(right_page.page_text())]


# ---- 输入（只在自己的展开期间吃键，不吃 WASD/SHIFT/I）--------------------

func _input(event: InputEvent) -> void:
	if not open:
		# 关着的时候只认「按 E 翻开脚下那本书」（见 _try_open_from_world），别的键一概不碰
		_try_open_from_world(event)
		return

	if event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		if not mb.pressed:
			return
		# 点页脚上的两个箭头（仿 Minecraft 的书）
		if mb.button_index == MOUSE_BUTTON_LEFT:
			for p in [left_page, right_page]:
				if p == null:
					continue
				var d := int(p.hit_arrow(mb.position - p.global_position))
				if d != 0:
					turn(d)
					get_viewport().set_input_as_handled()
					return
		elif mb.button_index == MOUSE_BUTTON_WHEEL_UP:
			turn(-1)
			get_viewport().set_input_as_handled()
		elif mb.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			turn(1)
			get_viewport().set_input_as_handled()
		return

	if event is InputEventKey:
		var k := event as InputEventKey
		if not k.pressed or k.echo:
			return
		# 直接用物理键判断，不依赖 InputMap 有没有重载（和 F11 的兜底同一理由）
		var code := k.keycode if k.keycode != 0 else k.physical_keycode
		match code:
			KEY_ESCAPE, KEY_E:
				close_view()
			KEY_LEFT, KEY_UP, KEY_PAGEUP:
				turn(-1)
			KEY_RIGHT, KEY_DOWN, KEY_PAGEDOWN:
				turn(1)
			_:
				return
		get_viewport().set_input_as_handled()


# ---- 底部提示 ------------------------------------------------------------

func _draw() -> void:
	var hint := L10nS.l10n_t(HINT)
	var w := font.get_string_size(hint, HORIZONTAL_ALIGNMENT_LEFT, -1, HINT_FS).x
	draw_string(font, Vector2((size.x - w) * 0.5, size.y - 5.0), hint,
		HORIZONTAL_ALIGNMENT_LEFT, -1, HINT_FS, Color(HINT_COL, 0.75))