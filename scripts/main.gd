extends Control

## 主控：输入分发 + 双轴状态。
##
## 输入一律用轮询（Input.is_action_pressed）而不是 _unhandled_input 里的事件。
## 原因：键盘按住会自动重复，事件会被连续收到，一按 W 就可能直接冲到 A5。
## 轮询 + 自己做重复计时，才能精确控制「推一帧」的节奏。
##
## 复用 move_up / move_down 做时间推进（HANDOFF §2.5），
## 语义靠 axis 分派，不另建 time_forward / time_back。

const PLAYER_SPEED := 180.0    # L12/M6：120→180（×1.5，世界同步放大 1.5 倍 ⇒ 观感不突变）
const STEP_DELAY := 0.30      # 按住后多久开始自动重复
const STEP_INTERVAL := 0.13   # 自动重复的间隔

## A1 · 脚步音的判据是「位移」，不是「按着键」，也不是帧：
## 180px/s 的步频 ≈ 3 步/s ⇒ 一步 60px。撞墙（move_space 顶着墙不动）时位移为 0，
## 因此不会响 —— 这正是「按帧触发会连响 13 次 / 贴着墙也哒哒响」那两个坑的解。
const STEP_STRIDE := 60.0

const Timeline = preload("res://scripts/timeline.gd")
const FrameData = preload("res://scripts/frame_data.gd")
const EvidenceStore = preload("res://scripts/evidence_store.gd")
const EvidenceArchive = preload("res://scripts/evidence_archive.gd")
const DiaryView = preload("res://scripts/diary_view.gd")
const Hearsay = preload("res://scripts/hearsay.gd")
const DiaryTexts = preload("res://scripts/diary_texts.gd")
const EndingForm = preload("res://scripts/ending_form.gd")
const EndingOutro = preload("res://scripts/ending_outro.gd")
const PauseMenu = preload("res://scripts/pause_menu.gd")

# 五个年代的时间轴色偏：越往后越冷、越灰
const YEAR_TINTS: Array = [
	Color(1.12, 1.04, 0.86),   # 1926 暖黄
	Color(1.02, 1.00, 0.90),   # 1951 稍冷
	Color(0.94, 0.96, 0.86),   # 1976 病绿
	Color(0.90, 0.92, 0.94),   # 2001 灰蓝
	Color(0.98, 0.98, 1.02),   # 2026 中性
]

@onready var world: Control = $CameraRig/WorldView
@onready var player: Node2D = $CameraRig/Player
@onready var camera_rig: Node2D = $CameraRig
@onready var hud: Control = $HUD

@onready var display: Node = $DisplayManager
@onready var map_view: Control = $MapView   # M 键全屏大地图（场景节点，见 scenes/main.tscn）

var tl: Timeline
var archive: Control = null          # 证物档案界面（代码动态建，挂 Main 下）
var _archive_i_down := false          # I 键边沿检测（轮询，不用事件）
var diary: Control = null            # 双日记对照界面（代码动态建，挂 Main 下）
var ending_form: Control = null      # 归档表（推理—结案，代码动态建，挂 Main 下）
var _ending_g_down := false          # G 键边沿检测（轮询，不用事件）
var outro: Control = null            # 结局收束层（落定出口后的黑幕，挂 Main 下）
var hearsay: Control = null          # 旁听字幕（走到某地自动听见两个人说话，挂 Main 下）
var pause_menu: Control = null       # Esc 暂停 / 设置菜单（代码动态建，建在最后 → 画在最上层）

var _esc_down := false       # Esc 边沿检测（轮询，不用事件）
var _overlay_prev := false   # 上一帧有浮层开着？（见 _process 里 Esc 那一段的注）

var _step_active := false    # 这一轮按住是否已经推过第一帧
var _repeating := false      # 是否已经进入连发阶段
var _hold_time := 0.0
var _last_hotspot: Dictionary = {}
var _f11_down := false       # F11 边沿检测（轮询，不用事件）
var _left_down := false      # H3 · 鼠标左键边沿检测（旁听推进用，轮询，不用事件）

## A1 · 脚步音状态
var _step_accum := 0.0       # 自上一次脚步音以来真正走过的像素
var _step_alt := false       # F5 · 同一材质内的两只脚：1.0 / 0.985 音高交替（避免机械感）


func _ready() -> void:
	tl = Timeline.new()
	if not tl.load_frames():
		push_error("帧表加载失败，游戏没法继续")
		return

	tl.axis_changed.connect(_on_axis_changed)
	tl.frame_changed.connect(_on_frame_changed)
	# house-spec §8.3：推时间不再被拒，改为「时代前进 + 卡墙虚化」。
	tl.out_of_range.connect(_on_out_of_range)
	tl.phasing_changed.connect(_on_phasing_changed)

	# A1 · 推帧音效：timeline 只负责在 ±1 分支里回调，发声在这里（原因见 timeline.gd 的注）。
	tl.sfx_fwd = _sfx_shift_fwd
	tl.sfx_back = _sfx_shift_back

	player.position = tl.char_pos
	camera_rig.setup_viewport(tl.world_size)
	# WorldView 是 Control 且挂在 Node2D（CameraRig）下：锚点不生效，必须显式给尺寸，
	# 否则 _draw 画在 0×0 上，整个场景看不到（只有玩家可见）。
	# set_deferred：等布局阶段结束后再设，避免「非对等锚点覆盖 size」WARNING。
	world.set_deferred("size", tl.world_size)
	camera_rig.set_target(tl.char_pos)
	# 玩家像素由 world_view 的 y-sort 循环画（DECIDE D4 方案 B）。
	# 这里只做注入：让 world_view 拿到节点引用，玩家状态靠 set_player_state() 每帧同步。
	world.set_player_ref(player)
	_make_archive()
	_make_diary()
	_make_ending_form()
	_make_outro()
	_make_pause_menu()
	# 读回上次存档的证物（跨启动持久化）。读不到就当空档案。
	EvidenceStore.load()
	_refresh_all()


## 建证物档案界面：动态挂 Main 下（与 HUD 同层，建在 HUD 之后 → 画在 HUD 上面）。
## 不改 scenes/main.tscn 的结构。
func _make_archive() -> void:
	archive = EvidenceArchive.new()
	archive.name = "EvidenceArchive"
	add_child(archive)


## 建双日记界面：动态挂 Main 下（与档案同层，建在 HUD 之后 → 画在 HUD 上面）。
## 正常情况下在世界里按 E 翻开书本（见 _try_open_diary）：磨坊账房的「账桌北头
## 柜格」那一格在 data/frames.json 里带 `"diary": "mill"`（A1/A2/A3 三帧各一条）。
func _make_diary() -> void:
	diary = DiaryView.new()
	diary.name = "DiaryView"
	add_child(diary)
	# 入档时让档案闪一下「已收集」
	diary.set("archive_hook", archive)


## 建归档表界面：动态挂 Main 下（建在日记之后 → 画在最上面）。
## G 键开关（见 _process）。理由是这张表是跨时代卷宗，随时可翻、随时可填；
## 填不填得完只影响记述变体，不影响能不能开。
func _make_ending_form() -> void:
	ending_form = EndingForm.new()
	ending_form.name = "EndingForm"
	add_child(ending_form)


## 建结局收束层：动态挂 Main 下（建在归档表之后 → 画在最上面，黑幕盖住一切）。
## 它是 `ending_form.exit_chosen` 唯一的监听者 —— 在这之前，落定出口这件事
## 全仓库没人接，玩家按完只看到表自己关掉。收束本身在 ending_outro.gd 里。
func _make_outro() -> void:
	outro = EndingOutro.new()
	outro.name = "EndingOutro"
	add_child(outro)
	# 用 Callable 字符串名调用：outro 的静态类型是 Control，上面没有 play()。
	ending_form.exit_chosen.connect(Callable(outro, "play"))
	# A1 · 收束音：触发点在 ending_outro.play() 里，发声由这里注入（见那边的注）。
	outro.sfx = _sfx_ending

	# H1 · 旁听字幕：建在最后 → 画在最上层。它自己不管暂停，靠 _process 每帧喂 tl。
	hearsay = Hearsay.new()
	hearsay.name = "Hearsay"
	add_child(hearsay)
	# A1 · 逐行配音：字幕每开始出第 i 行播第 i 句；收场（出半径 / 切轴 / 世界停）停声。
	hearsay.line_started.connect(_on_hearsay_line)
	hearsay.voice_stopped.connect(_on_hearsay_stop)
	# H2 · 语音驱动节奏：字幕每帧问一句「这一句还在响吗」，播完才出下一行。
	# hearsay.gd 里不能写 autoload 名 `Aud`（-s 单测 preload 时它还没注册），所以探针从这里注入。
	# 注意：这里**不能**写成 Callable(Aud, ...) —— 把 autoload 当值引用，`-s` 单测下
	# 编译期就报 Identifier not found: Aud（成员调用能过，作为值传参过不了）。
	# 所以走字符串取节点，运行时才解析。
	var aud_node := get_node_or_null("/root/Aud")
	if aud_node != null:
		hearsay.call("set_voice_probe", Callable(aud_node, "is_voice_playing"))


## 建暂停 / 设置菜单：动态挂 Main 下（建在最后 → 画在最上层，盖住旁听字幕）。
## 它自己管暂停（复用 ending_outro.gd 的 _pause_tree 语义），这里只注入两件事：
## 换语言后的重绘回调（HUD 检视卡缓存了译文）、以及菜单里的「返回标题 / 退出」。
func _make_pause_menu() -> void:
	pause_menu = PauseMenu.new()
	pause_menu.set("on_lang_changed", Callable(self, "_on_lang_changed"))
	add_child(pause_menu)


## 暂停菜单里换了语言：把缓存过译文的地方刷一遍。
## HUD 的顶条 / 底部提示 / 年份地点都是 _draw 里现取 L10nS 的，重画即可；
## 检视卡（hotspot_title / hotspot_text）是 show_hotspot() 时缓存好的，
## 必须拿原始中文字典重灌一次才会重新翻译。
func _on_lang_changed() -> void:
	if hud == null:
		return
	if not _last_hotspot.is_empty():
		hud.show_hotspot(_last_hotspot)
	else:
		hud.queue_redraw()


## 脚下那一格如果是一条「书」热点，就翻开它。返回是否翻开了。
## 契约：热点字典里加 `"diary": "<书 id>"`（A1/A2 是 mill_fake、A3 是 mill），
## 由 `DiaryView.try_open_at()` 按 id 取文本 —— 这里不再写死任何 id。
func _try_open_diary() -> bool:
	if diary == null:
		return false
	if not bool(diary.call("try_open_at", tl)):
		return false
	# 翻开书会顺手入档一份副本 ⇒ 同 _do_inspect：新证据可能让隐藏家具现身，
	# 家具碰撞缓存得作废，否则看得见走不过去。
	if tl != null:
		tl.invalidate_furniture_cache()
	# 音效与入档都在 try_open_at() 里做过了，这里只补「让开 HUD」
	_set_hud_hidden(true)
	return true


## 档案开着的时候把 HUD 让开。
## ⚠️ 兄弟节点里 HUD 排在 archive 前面，档案面板只盖住中间一块，
## HUD 的顶栏（y<36）和检视卡（x=40 起）会露在面板边缘 —— 直接隐藏 HUD 更干净。
func _set_hud_hidden(hidden: bool) -> void:
	if hud == null:
		return
	if hud.visible == not hidden:
		return
	hud.visible = not hidden
	if not hidden:
		# 重新显示时把检视文字补回来（visible=false 期间 show_hotspot 的状态还在）
		hud.queue_redraw()


func _process(delta: float) -> void:
	if tl == null:
		return

	# H1 · 旁听：最先喂一帧。旁听不打断行走（边走边听见），所以放在下面那条
	# 「世界停」的 return 之前；切轴/开档由 hearsay.update() 自己判定压掉。
	if hearsay != null:
		hearsay.update(tl)

	# F11 全屏：轮询 + 边沿检测（事件版收不到，见 display_manager.gd 注释）
	# 多路触发，任一可用即生效：
	#   1. project.godot 的 toggle_fullscreen action（物理键 F11）
	#   2. 裸键 is_key_pressed(KEY_F11)（不依赖 InputMap 是否重载）
	#   3. Alt+Enter（传统全屏快捷键，副作用是 F11 被别的程序占用时还有后路）
	# 编辑器里改过 project.godot 的输入映射后**必须重启编辑器**，InputMap 才会重新载入。
	var fs_now := false
	if InputMap.has_action("toggle_fullscreen") and Input.is_action_pressed("toggle_fullscreen"):
		fs_now = true
	elif Input.is_key_pressed(KEY_F11) or Input.is_physical_key_pressed(KEY_F11):
		fs_now = true
	elif Input.is_key_pressed(KEY_ENTER) and Input.is_key_pressed(KEY_ALT):
		fs_now = true
	if fs_now and not _f11_down and display != null:
		var before := DisplayServer.window_get_mode()
		display.toggle()
		var after := DisplayServer.window_get_mode()
		if after == before:
			# 引擎拒绝了切换。最常见原因：游戏被嵌在 Godot 编辑器里运行
			# （日志里会出现 "Embedded window only supports Windowed mode."）。
			# 这种情况下全屏在引擎层就被禁止，代码怎么改都没用。
			print("[全屏] 切换失败（mode 仍是 ", after, "）。若控制台出现 ",
				"'Embedded window only supports Windowed mode'，说明游戏跑在编辑器",
				"嵌入式窗口里 —— 请关掉嵌入，或用命令行启动游戏。")
		else:
			print("[全屏] 切换完成 → mode=", after, " size=", DisplayServer.window_get_size())
	_f11_down = fs_now

	# 证物档案：I 键开关（边沿检测 + 轮询，和 F11 同一套路子）。
	# 输入映射 archive 动作（project.godot，物理键 I）为主，裸键 KEY_I 兜底
	# （改了 project.godot 没重启编辑器时 InputMap 可能还是旧的）。
	var archive_now := false
	if InputMap.has_action("archive") and Input.is_action_pressed("archive"):
		archive_now = true
	elif Input.is_key_pressed(KEY_I) or Input.is_physical_key_pressed(KEY_I):
		archive_now = true
	if archive_now and not _archive_i_down and archive != null:
		archive.toggle()
		Aud.play("ui_toggle")
	_archive_i_down = archive_now

	# 归档表：G 键开关（边沿检测 + 轮询，和 I / F11 同一套路子）。
	# 开表时传当前年代进去当「归档员」依据（归档员随帧，见 ending_report.gd）。
	# ⚠️ 这一段必须留在下面的停世界 return **之前**，否则表开着按 G 关不掉。
	var ending_now := Input.is_key_pressed(KEY_G) or Input.is_physical_key_pressed(KEY_G)
	if ending_now and not _ending_g_down and ending_form != null and tl.current() != null:
		ending_form.toggle(tl.current().year)
		Aud.play("ui_toggle")
	_ending_g_down = ending_now

	# 档案 / 书本 / 归档表开着的时候，游戏逻辑全停（不响应行走 / 时间轴推帧 / SHIFT 切时代 / E 检视）。
	# ⚠️ SHIFT 与 E 的处理必须放在这个判断**之后** —— 开着档案时世界是停的，
	#    否则玩家能一边翻档案一边切时代、顺手把新年代证物也收了。
	# 书本的「合上」走 DiaryView._input（E / Esc），不吃这一段；
	# 归档表自己吃 ↑↓←→ / Tab / Enter / Esc / F（见 ending_form.gd 的 _handle_keys）。
	# _overlay_prev 记的是「上一帧有没有浮层」：书本 / 地图的 Esc 在 _input 里当帧就关，
	# 它们关掉的这一帧 _process 才走到这里 —— 没有这个标记，按 Esc 合书会顺手弹出暂停菜单。
	var overlay_now: bool = (archive != null and archive.is_open()) or (diary != null and diary.is_open()) \
			or (ending_form != null and ending_form.is_open()) \
			or (map_view != null and map_view.is_open()) \
			or (outro != null and bool(outro.call("is_playing")))
	var overlay_prev: bool = _overlay_prev
	_overlay_prev = overlay_now
	if overlay_now:
		player.walking = false
		_set_hud_hidden(true)
		# 这一帧的 Esc 归浮层：边沿也一起记下来。否则「按住 Esc 关档案 / 关归档表」
		# （它们自己轮询 Esc）松手之前，浮层关掉的下一帧会直接把暂停菜单弹出来。
		_esc_down = Input.is_action_pressed("ui_cancel") or Input.is_key_pressed(KEY_ESCAPE)
		return
	_set_hud_hidden(false)

	# ↓↓↓ 开档时不响应的两个动作放在这里 ↓↓↓
	# SHIFT 切时代：档案开着就跳过（档案是跨时代卷宗，翻它不该动世界）。
	if Input.is_action_just_pressed("shift_axis"):
		tl.toggle_axis()
		Aud.play("axis")

	# E：旁听范围内先归旁听（H2：进半径只提示，按 E 开腔 / 再按 E 停）；
	# 其次脚下有「书」就翻开（顺手入档一份副本），最后才是检视。
	# 书开着时到不了这里（上面那条 return 挡着）；合书由 DiaryView 自己吃 E，
	# just_closed() 防止同一次按键「合上又被立刻翻开」。
	if Input.is_action_just_pressed("inspect"):
		if hearsay != null and bool(hearsay.call("wants_interact")):
			hearsay.call("interact")
		elif diary != null and diary.just_closed():
			pass
		elif not _try_open_diary():
			_do_inspect()

	# H3（任务书 §4）· 旁听播放期间（LINE/WAIT）：
	#   · 空格（ui_accept）与鼠标左键 → 继续（hearsay.advance()）；
	#   · Esc → 立刻关掉（hearsay.close()）；
	#   · 移动键 → 下面统一丢弃，player 收不到输入。
	# E 已经在上面按「开关」处理过（interact() 里 open→close），这里不再管它。
	var h_open := hearsay != null and bool(hearsay.call("is_open"))
	var space_just := Input.is_action_just_pressed("ui_accept")
	var click_now := Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT)
	if h_open:
		if Input.is_action_just_pressed("ui_cancel"):
			hearsay.call("close")
		elif hearsay_continue_pressed(space_just, click_now, _left_down):
			hearsay.call("advance")
	_left_down = click_now

	# Esc · 暂停 / 设置菜单（P1）。
	# 位置有讲究：必须在上面那条「停世界」return **之后**（浮层开着时 Esc 归浮层），
	# 也要在旁听块**之后**（旁听开着时 Esc 先收字幕），还要在移动之前（下面靠它短路）。
	# 三个「这一帧不能开」的来源：旁听刚开着 → Esc 已用掉；浮层上一帧还开着 →
	# 那个 Esc 是拿去关浮层的；浮层这一帧刚被 Esc 关掉（diary / map 在 _input 里关）→
	# just_closed() 挡一下。少了任何一条，「按 Esc 合书」都会顺手弹出暂停菜单。
	var esc_now := Input.is_action_pressed("ui_cancel") or Input.is_key_pressed(KEY_ESCAPE)
	var overlay_busy: bool = overlay_prev \
			or (diary != null and diary.just_closed()) \
			or (map_view != null and map_view.just_closed())
	if esc_now and not _esc_down and not h_open and not overlay_busy and pause_menu != null:
		pause_menu.call("toggle")
	_esc_down = esc_now

	# 锁移动：`is_open()` 在上面已经算过一遍 —— 若这一帧 advance()/close() 刚收了口，
	# 这里就立刻放行，不会出现「关掉之后还得走一下才动」的粘滞感（任务书 §4）。
	# 暂停菜单开着时 world 已经被 get_tree().paused 冻住了，但它自己也要挡一道：
	# 菜单的开关走的是轮询，暂停生效前的那一帧还在跑（单测手动 _process 时也走这里）。
	var move_locked := (hearsay != null and bool(hearsay.call("is_open"))) \
			or (pause_menu != null and bool(pause_menu.call("is_open")))
	if move_locked:
		# 输入直接丢弃，且把「按住 / 连发」状态清零：放开后再按才是新的一次行走。
		player.walking = false
		_step_accum = 0.0
		_step_active = false
		_repeating = false
		_hold_time = 0.0
	elif tl.axis == Timeline.Axis.SPACE:
		_process_space(delta)
	else:
		_process_time(delta)

	player.position = tl.char_pos
	# 小地图每帧要玩家坐标（hud.sync 只在切帧/切轴时调，不够）。
	# 档案开着时 _process 在上面已 return ⇒ 开档小地图停更，符合「开档世界停」。
	hud.sync_player(tl.char_pos)
	camera_rig.set_target(tl.char_pos)
	# 屋顶要不要画取决于「玩家站没站在 wings 里」（house-spec §4.8.4）。
	# 遮挡顺序取决于玩家脚线（y-sort）。所以整套玩家状态都喂给 world_view。
	# set_player_state 内部有等值判断，不动就不重绘。
	world.set_player_state(tl.char_pos, player.facing, player.walking,
		player.walk_phase, tl.phasing, tl.axis == Timeline.Axis.TIME)


func _process_space(delta: float) -> void:
	# R1c（2026-11-27 用户口径）：虚化中不是「A/D 往里往外」，而是**正常速度连续四向移动**
	# —— 人半透明地穿墙走，走到墙外那一刻自动实体化。
	# 不走 move_space()：它在虚化期间 is_walkable() 恒真，且**不知道要退出虚化**
	# （会一直穿下去）；位移统一走 timeline.move_phased()，它负责「出墙即实体」。
	if tl.phasing:
		var held := _process_phasing(delta, true)
		player.walking = held
		if held and not _last_hotspot.is_empty():
			_clear_hotspot()
		return

	var dir := Vector2(
		Input.get_action_strength("move_right") - Input.get_action_strength("move_left"),
		Input.get_action_strength("move_down") - Input.get_action_strength("move_up")
	)
	if dir.length() > 1.0:
		dir = dir.normalized()

	var moving := dir != Vector2.ZERO
	if moving:
		var before := tl.char_pos
		tl.move_space(dir * PLAYER_SPEED * delta)
		player.facing = dir
		player.walk_phase += delta
		# A1 · 脚步音按「这一步真的挪了多少像素」触发（撞墙没有位移 ⇒ 不响）。
		# F5 · 再按脚下材质挑素材（草 / 路 / 田），见 _tick_footstep。
		_tick_footstep(before.distance_to(tl.char_pos), tl.char_pos)
	else:
		_step_accum = 0.0
	player.walking = moving

	# 走到别处就收起上一次的检视文字
	if moving and not _last_hotspot.is_empty():
		_clear_hotspot()


func _process_time(delta: float) -> void:
	var dir := 0
	if Input.is_action_pressed("move_up"):
		dir = 1
	elif Input.is_action_pressed("move_down"):
		dir = -1

	if dir != 0:
		player.walk_phase += delta
		player.facing = Vector2.UP if dir > 0 else Vector2.DOWN

	# 虚化中 W/S 照旧推时间（house-spec §8.3 / R1c §1.5：时间轴手感不变），
	# 横移仍可用（four_way=false：W/S 归时间轴，只吃左右）—— 所以这里不 return。
	var phased := false
	if tl.phasing:
		phased = _process_phasing(delta, false)

	player.walking = dir != 0 or phased
	if dir == 0:
		_step_active = false
		_repeating = false
		_hold_time = 0.0
		return

	if not _step_active:
		# 第一次按下：立刻推一帧，然后开始计时等长按
		_step_active = true
		_repeating = false
		_hold_time = 0.0
		_step_time(dir)
		_after_time_step()
		return

	# 长按：超过 STEP_DELAY 后开始按 STEP_INTERVAL 连发
	_hold_time += delta
	if not _repeating:
		if _hold_time >= STEP_DELAY:
			_repeating = true
			_hold_time = 0.0
			_step_time(dir)
			_after_time_step()
		return

	if _hold_time >= STEP_INTERVAL:
		_hold_time -= STEP_INTERVAL
		_step_time(dir)
		_after_time_step()


## 室内推时间轴（2026-11-29 lead 三次定稿）：**留在室内、坐标一像素不动**，只是当前帧变了。
## 房屋是完整地图的一部分 ⇒ 室内家具/墙体随年份刷新（world_view 每次换帧自己重算）。
## 这里只做一件事：`tl.step_time()` 换帧后会把 char_pos 吸附到新帧的「就近可站格」，
## 室内必须原样保留坐标，否则「同一年、同一栋、同一个位置」就不成立了。
## 兜底（切到的那一帧这栋房子压根不存在）不需要这里写：world_view.refresh_interior()
## 换帧后找不到屋体 ⇒ interior_house 置空 ⇒ 相机放开、遮罩 150ms 淡出 = 自动回外部地图，
## 落点本来就是映射后的同一坐标。
func _step_time(dir: int) -> void:
	var was_inside: bool = world.is_interior()
	var keep: Vector2 = tl.char_pos
	tl.step_time(dir)
	if was_inside:
		tl.char_pos = keep
		player.position = keep
		camera_rig.set_target(keep)


func _after_time_step() -> void:
	# 时间变了，脚下的检视点也变了，收起旧文字
	_clear_hotspot()


# ---- A1 · 音频接线（8 个音效 key 的落点都在这个文件的这一节 + 三处注入）------
#
# ⚠️ 为什么发声函数长得像「转发一层」：`timeline.gd` / `ending_outro.gd` 都被 `-s`
# 单测在 autoload 注册之前 preload，那两个文件里**不能**写 autoload 全局名 `Aud`
# （实测 `Compile Error: Identifier not found: Aud`，会让 greybox/phasing/
# ending_outro 三套单测直接编译失败）。所以「什么时候响」留在原文件，
# 「怎么响」= `Aud.play("<key>")` 的字面量收在这一节里，由 _ready / _make_outro 注入。

## A1 · 脚步音（走满 STEP_STRIDE 响一声）。
## `player.walk_phase` 不是「0..1 循环的走路相位」：player.gd 把它当**单调累加的秒数**用
## （`absf(sin(walk_phase * WALK_FREQ))` 算上下摆动、`int(walk_phase * WALK_FREQ) % 4` 算帧），
## 所以任务书写的「跨过 0.5 边界」按字面读既和位移无关、也会把一步切成两半。
## 这里改用位移判据：真正走满 STEP_STRIDE(=60px) 才响一声（≈3 步/秒）。
##
## F5 · 材质：这一步踩在草 / 路 / 田上响不同的素材（判类在 Aud.footstep_material，
## 口径和 world_view 的画法对齐）。`at` 用**走完这一步之后**的 `tl.char_pos`——响的是
## 新落点脚下的材质。同一材质内部靠 `_step_alt` 做 ±1.5% 音高交替（两只脚），
## 比原来看起来「step_1 / step_2 两条素材」更省素材，也不会有两条尾巴打架。
func _tick_footstep(moved: float, at: Vector2) -> void:
	_step_accum += moved
	if _step_accum < STEP_STRIDE:
		return
	# 一帧最多补一声（卡顿时别一口气连响两下）
	_step_accum = fmod(_step_accum, STEP_STRIDE)
	var key := "step_grass"
	var cur := tl.current()
	if cur != null:
		key = Aud.footstep_key(cur.shapes, at)
	Aud.play(key, 1.0 if _step_alt else 0.985)
	_step_alt = not _step_alt


## A1 · 时间轴推帧：timeline.step_time() 读到 +1 分支时回调这里。
func _sfx_shift_fwd() -> void:
	Aud.play("shift_fwd")


## A1 · 时间轴推帧：timeline.step_time() 读到 −1 分支时回调这里。
func _sfx_shift_back() -> void:
	Aud.play("shift_back")


## A1 · 落定出口、收束黑幕开始的那一刻（由 ending_outro.play() 回调）。
func _sfx_ending() -> void:
	Aud.play("ending")


## A1 · 旁听字幕每开始出第 i 行 → 播第 i 句配音。
func _on_hearsay_line(scene: String, line: int) -> void:
	Aud.play_voice(scene, line)


## A1 · 旁听收场（走出半径 / 切轴 / 世界停 / 换 zone）→ 掐掉配音。
func _on_hearsay_stop() -> void:
	Aud.stop_voice()


## H3（任务书 §7 H4）· 旁听「继续」的唯一判据：空格按下沿，或鼠标左键按下沿（按住不重复触发）。
## 抽成函数是为了门禁能直接验「空格与左键等价」这两条路径，而不是在 _process 里内联判断。
func hearsay_continue_pressed(space_just: bool, click_now: bool, click_prev: bool) -> bool:
	return space_just or (click_now and not click_prev)


func _do_inspect() -> void:
	var f := tl.current()
	var h := f.hotspot_at(tl.char_pos)
	if h.is_empty():
		_clear_hotspot()
		hud.show_hotspot({})
		return
	_last_hotspot = h
	hud.show_hotspot(h)
	_collect_evidence(h, f)


## 检视命中 → 证物入档（逆转裁判式收集）。
## 模型（v2）：一件物件 = 一张卡，卡内按年代追加观察记录。
## 归一键（任务书 §2.1）：
##   规则 A 家具 = "<房屋族>::<家具名>"（同一栋房子换 id 仍是同一件）
##   规则 B 地标 = title 第一个「·」之前的主体名（地标状态变了还是同一件）
##   规则 C 家具带 "族::" 前缀、地标不带 ⇒ 两个命名空间互不混
##             （mill::老井 永远不会跟 老井 合成一张卡，这是有意保留）。
func _collect_evidence(h: Dictionary, f: FrameData) -> void:
	var title := String(h.get("title", ""))
	if title == "":
		return
	var house_id := String(h.get("house_id", ""))
	var key := ""
	var source := ""

	if house_id != "":
		# 房屋家具：归一键 = 族::家具名；来源 = 房子名 · 年份
		key = EvidenceStore.furniture_key(house_id, String(h.get("furniture", title)))
		source = "%s · %d" % [_short_house_name(String(h.get("house_name", ""))), f.year]
	else:
		# 世界地标：归一键 = 「·」之前的主体名；来源 = 年份 · 村中
		key = EvidenceStore.landmark_key(title)
		source = "%d · 村中" % f.year

	var res := EvidenceStore.try_collect(key, title, source, String(h.get("text", "")), f.year)
	if res == EvidenceStore.RESULT_DUPLICATE:
		# 同年代已经记过了 → 什么都不做（去重）。
		return
	EvidenceStore.save()
	# 新证据可能让「隐藏家具」现身（墙基暗龛）⇒ 家具碰撞缓存必须作废，
	# 否则画面里已经有了、人却走不过去，直到跳帧才恢复。
	if tl != null:
		tl.invalidate_furniture_cache()
	# A1：真正写进档案的那一下响（RESULT_DUPLICATE 上面已经 return，重复检视不响）。
	Aud.play("collect")
	if archive != null:
		archive.flash_collected(title, res == EvidenceStore.RESULT_NEW_CARD)


## 房子全名形如「磨坊 · A1 1926（旧砖、无暗龛）· 加害方根」，
## 来源标签只要房子名，后面是设定备注，不给玩家看。
## 名字形态很杂（「陆家（一字形）」「周家 · 长工房」「磨坊 → 粮站」「粮站」），
## 所以取第一段后剪掉括号注记；改名链（磨坊 → 粮站）保留 —— 那是那栋房子的本名。
func _short_house_name(full: String) -> String:
	if full == "":
		return "旧屋"
	var head := full.split("·")[0].strip_edges()
	# 「陆家（一字形）」剪掉括号里的注记
	var paren := head.split("（")[0].split("(")[0].strip_edges()
	return paren if paren != "" else "旧屋"


func _clear_hotspot() -> void:
	_last_hotspot = {}
	if hud != null:
		hud.show_hotspot({})


func _on_axis_changed(axis: int) -> void:
	camera_rig.set_time_mode(axis == Timeline.Axis.TIME)
	hud.flash_axis()
	_refresh_all()


func _on_frame_changed(_index: int, _frame: FrameData) -> void:
	_refresh_all()


func _on_out_of_range(_index: int) -> void:
	# 到时间轴这一头了：提示一下，不做位移、不改时代（house-spec §8.3）。
	hud.flash_bounds()


func _on_phasing_changed(on: bool) -> void:
	# 虚化只影响玩家自己的观感（半透明 + 冷色），不闪屏、不震屏。
	hud.set_phasing(on)
	player.queue_redraw()


## 虚化位移输入（house-spec §8.3 / R1c，2026-11-27 用户口径）：
## **正常速度连续四向移动，角色半透明** —— 不再是 A/D 离散步子、也不再弹射。
##
## four_way=true（空间轴）：WASD / 方向键全是位移，`dir.normalized() * PLAYER_SPEED * delta`，
##   与平时行走同一套速度（不因为虚化变快变慢）。
## four_way=false（时间轴）：W/S 归时间轴推帧（§1.5），这里只吃左右横移，
##   否则推年份和横移会抢同一个键。
## 碰撞：不查 is_free（要能穿墙），只由 timeline.move_phased() 守世界边界；
##   走出实体那一帧 timeline 内部 exit_phasing()，本帧起 is_walkable() 恢复查实体。
## 返回这一帧是否有位移输入（给 player.walking 用）。
func _process_phasing(delta: float, four_way: bool = true) -> bool:
	var dir := Timeline.dir_from_strengths(
		Input.get_action_strength("move_left"),
		Input.get_action_strength("move_right"),
		Input.get_action_strength("move_up"),
		Input.get_action_strength("move_down"),
		four_way)
	if dir == Vector2.ZERO:
		return false

	player.facing = dir
	player.walk_phase += delta
	# 虚化期间**不响脚步音**：穿墙不该有踩地声，所以这里刻意不调 _tick_footstep。
	tl.move_phased(dir * PLAYER_SPEED * delta)
	_clear_hotspot()
	return true


func _refresh_all() -> void:
	var f := tl.current()
	var is_time := tl.axis == Timeline.Axis.TIME

	world.show_frame(f, is_time)
	world.set_year_tint(_tint_for(tl.index))
	# 换帧后 wings 会变，屋顶显隐必须按新数据重算（§4.8.4 陷阱：不能缓存布尔）
	# 玩家状态也一并同步 —— 排序键靠脚线，切帧时脚线不变也要保证状态新鲜。
	world.set_player_state(tl.char_pos, player.facing, player.walking,
		player.walk_phase, tl.phasing, is_time)

	player.time_mode = is_time
	player.queue_redraw()

	hud.sync(is_time, tl.index, tl.frame_max(), f)


func _tint_for(i: int) -> Color:
	if i >= 0 and i < YEAR_TINTS.size():
		return YEAR_TINTS[i]
	return Color.WHITE