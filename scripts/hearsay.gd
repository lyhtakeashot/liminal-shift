extends Control

## H1/H2/H3 · 旁听字幕：走到村里的某个地方，听见两个人说话。
##
## 规矩（`docs/npc.md` §2.1 + `docs/PROMPT-hearsay-exec.md` §1、§4）：
##   · **主角不开口**，但 H2 起**要按键才开腔**：踏进半径只显示一行
##     `〔有人在说话〕按 E 听`；按 E 才开始逐行出字 + 配音；再按 E 停。
##   · **只在空间轴可听**：`tl.axis != Timeline.Axis.SPACE` 时立刻压掉。
##     时间轴里没有声音（那是「物证」的地盘），这是世界观的硬设定，不是省事。
##   · **永远不进归档表**：本文件一个 `EvidenceStore` 都不碰，也不复用
##     `EvidenceArchive` 的卡片 —— 人嘴只给方向，物证才给结论（§2.3）。
##   · 台词**逐字**来自 `docs/npc.md` §5.5，运行时数据在 `data/frames.json`
##     每帧的 `"hearsay"` 顶层键（`at` = 圆心世界坐标，`radius` = 听觉半径）。
##
## H3（`docs/PROMPT-hearsay-v3-exec.md` §3）改成**一次一句 + 空格/左键推进**，状态机：
##   IDLE      不在任何 zone 内，或不在旁听
##   PROMPT    在 zone 内、未开腔，只显示〔有人在说话〕按 E 听
##   LINE(i)   正在播第 i 行：typewriter 出字 + 语音第 i 条
##   WAIT(i)   第 i 行已说完（typewriter 完成 且 语音播完/无配音），
##             非最后一行：停 `LINE_GAP` 秒后**自动**进 LINE(i+1)（F4 句间停顿）；
##             最后一行：停在 WAIT 等空格或点击（不自动关）
##   · PROMPT 按 E → LINE(0)
##   · LINE(i) 期间 advance() → 掐掉配音、立刻 WAIT(i)（= 跳过本行）
##   · WAIT(i) 期间 advance() → 立刻 LINE(i+1)（不等 LINE_GAP）；i 是最后一行则关闭
##   · LINE/WAIT 期间按 E 或 Esc → 立刻关闭（E 只开关，不推进）
##   · 播放期间走开 / 换 zone / 关掉 → 计冷却；正常看完（推进到结尾）不计
##
## 取字体走 `hud.gd` 的路子（`ThemeDB.fallback_font`）——**不许 new FontFile**：
## 项目没带字体资源，自造一个会把中文全画成方块。

const Timeline = preload("res://scripts/timeline.gd")

const FRAMES_PATH := "res://data/frames.json"

## 状态机（任务书 §3）。对外只暴露 state_name()，内部用这个枚举。
enum State { IDLE, PROMPT, LINE, WAIT }

## —— A1 · 语音接线（任务书 §2.3）——
## 每**开始**显示一行就发一次：`line` 是行下标 0..3，和 `assets/audio/voice/<scene>_<line>.wav` 一对一。
## 本文件不直接调 `Aud`：`-s` 单测（hearsay_check）在 autoload 注册之前就 preload 本文件，
## 写 autoload 全局名会 `Identifier not found: Aud` 直接编译失败。发声由 main.gd 接信号去做。
signal line_started(scene: String, line: int)
## 收场（走出半径 / 切轴 / 世界停 / 换 zone / 再按 E / 跳过本行）→ 语音必须跟着停。
signal voice_stopped()

## —— 版式（1280×720 口径；宽度按字幕块自己的 size 居中）——
const BOX_W := 520.0        # 任务书 §4：宽约 520px
const LINE_H := 28.0
const PAD_X := 16.0
const PAD_Y := 12.0
const FONT_SIZE := 20
const HINT_SIZE := 14
const BOTTOM_GAP := 40.0    # 字幕块下沿离屏幕底边的距离

## —— 节奏 ——
const LINE_TIME := 0.28     # 每行出完耗时（不是每字）；没配音的行就按这个往下走
## F4 · 句间停顿：一句语音播完、字也出完之后，停这么久再自动进下一行。
## 这就是用户听到的「句号处的停顿」——配音是逐句独立合成的 WAV，
## 句末本身没有留白，靠这里补。0.35s ≈ 一次自然换气的长度（可调：
## 调到 < 0.2 仍会听成一串，调到 > 0.8 会显得拖沓）。
## 最后一行不受它影响：停在 WAIT 等玩家按键（见 _tick_wait）。
const LINE_GAP := 0.35
const FADE_TIME := 0.25     # 走出半径的淡出
const COOLDOWN := 1.5       # 广播期间走开/关掉之后，再走进才重播
## 单行配音最长等多久。配音探针异常（永远返回 true / 播放器卡住）时强制往下走，
## 否则最后一行会把自己钉死在这一行 —— 这是任务书 §2.2 明确要求的兜底。
const VOICE_MAX := 12.0

## —— 提示行（H2：进半径只在字幕块的同一位置显示这一行）——
const PROMPT_TEXT := "〔有人在说话〕按 E 听"
## —— WAIT 态右下角的「继续」提示（H3 §5：小字号、COL_B、不闪烁）——
const CONTINUE_HINT := "▽ 空格 / 点击"

## —— 颜色（甲方沿用 HUD 正文色；乙方略暗一档）——
const COL_A := Color(0.88, 0.86, 0.78)
const COL_B := Color(0.70, 0.68, 0.61)
const COL_BG := Color(0.06, 0.05, 0.04, 0.70)
const COL_EDGE := Color(0.55, 0.48, 0.38, 0.55)

var font: Font = ThemeDB.fallback_font

## H2 · 配音探针：无参 Callable，返回 bool（true = 当前这句配音还在响）。
## main.gd 注入 `Aud.is_voice_playing`；单测注入假探针。
## **默认无效** ⇒ 退回纯 LINE_TIME 节奏（headless 单测 / 没有 Aud 时都靠这条兜底）。
var _voice_probe: Callable = Callable()

## frame id -> Array[Dictionary]（who / scene / at:Vector2 / radius:float / lines:Array）
var _zones: Dictionary = {}
var _loaded := false

var _lines: Array = []          # 正在播的这一条的台词（String）；淡出期间保留供最后一帧画
var _scene := ""                # 正在播的这一条的语音场景 id（"" = 没有配音）
var _voice_on := false          # 当前是否已发过 line_started 且还没停（防重复 voice_stopped）
var _inside_key := ""           # 当前所在的 zone 标识（"" = 不在任何 zone 里）
var _zone: Dictionary = {}      # 当前所在 zone 的完整字典（按 E 开腔时用）
var _line_i := 0                # 当前这一行的下标（LINE/WAIT 都指它）
var _line_t := 0.0              # 当前这一行已过的时间（含等配音的时间）
var _wait_t := 0.0              # WAIT 态已停的秒数（F4 句间停顿计时；advance 立刻推进时清零）
var _typewriter_done := false   # 这一行的字是否已经出完
var _state: int = State.IDLE    # 任务书 §3 的四个状态
var _alpha := 0.0               # 当前不透明度（淡入/淡出都靠它）
var _prompt_hold := false       # 提示行是否还挂在画面上（淡出期间要保持能画出来）
var _cool := 0.0                # 冷却剩余
var _t_prev_usec := 0           # 上一次 update 的挂钟时刻（算真实步长用）


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	visible = true
	_ensure_data()


## main.gd 注入 `Aud.is_voice_playing`（autoload 名不能写进本文件，见文件头）。
func set_voice_probe(cb: Callable) -> void:
	_voice_probe = cb


## 每帧由 main.gd 调：内部读 tl.char_pos / tl.axis / tl.current()。
func update(tl) -> void:
	if tl == null:
		hide_now()
		return
	# 只有空间轴有声音。切到时间轴 = 立刻闭嘴（不是淡出）。
	if int(tl.axis) != int(Timeline.Axis.SPACE):
		hide_now()
		return
	# 世界停着（档案 / 书本 / 归档表 / 收束黑幕）时字幕不该盖在面板上。
	# 主流程停世界时会把 HUD 藏起来，这里借那个信号，不另建一套暂停标志。
	if _world_paused():
		hide_now()
		return

	var f = tl.current()
	if f == null:
		hide_now()
		return

	_ensure_data()
	var z := _zone_at(String(f.id), tl.char_pos)
	if z.is_empty():
		# 走出半径：逻辑上立刻「听不见」，画面留 0.25s 淡出（台词不再往下出）。
		# 播放期间走开才算冷却；只亮着提示时走开不计。
		if is_open():
			_cool = COOLDOWN
		_soft_close()
		# `_inside_key` 一律清掉 —— 冷却期间走出去了，回来才算「重新走进」。
		_inside_key = ""
		_zone = {}
		_tick_visual(_dt())
		return

	# 换 zone（开着的时候走到另一处）：先收掉上一处（按「播放期间关掉」计冷却）。
	var zk := String(z["_key"])
	if _inside_key != "" and zk != _inside_key and is_open():
		_cool = COOLDOWN
		_soft_close()
	_inside_key = zk
	_zone = z
	_tick_visual(_dt())


## H2/H3 · main.gd 的 E 分发先问这一句：这次按键是不是该归旁听。
## 正在播（LINE/WAIT，再按 E 停）或提示亮着（按 E 开腔）都算。
func wants_interact() -> bool:
	return is_open() or _state == State.PROMPT


## H3 · 是否处于「旁听中」（LINE 或 WAIT）。main.gd 用它锁移动 / 接空格与左键。
func is_open() -> bool:
	return _state == State.LINE or _state == State.WAIT


## H3 · 门禁读的四个状态名（"IDLE" / "PROMPT" / "LINE" / "WAIT"）。
func state_name() -> String:
	match _state:
		State.PROMPT:
			return "PROMPT"
		State.LINE:
			return "LINE"
		State.WAIT:
			return "WAIT"
		_:
			return "IDLE"


## H3 · 空格 / 鼠标左键的统一入口（任务书 §6）。
## LINE  → 跳过本行（掐配音、字立刻出完），进 WAIT(i)，返回 true；
## WAIT  → **立刻**进下一行（LINE(i+1)，不等 LINE_GAP），最后一行的 WAIT 则关闭，返回 true；
## 其它  → 什么都不做，返回 false（不消费按键）。
func advance() -> bool:
	if _state == State.LINE:
		# 跳过本行配音：掐声 + 字立刻全露，当帧就进 WAIT。
		_stop_voice()
		_typewriter_done = true
		_line_t = maxf(_line_t, LINE_TIME)
		_wait_t = 0.0
		_state = State.WAIT
		if is_inside_tree():
			queue_redraw()
		return true
	if _state == State.WAIT:
		if _line_i + 1 < _lines.size():
			_next_line()
		else:
			# 最后一行推进 → 正常看完，关闭（不计冷却，任务书 §3）。
			_finish()
		return true
	return false


## H3 · E / Esc / 外部收口：播放期间关掉要计冷却（任务书 §3）。
func close() -> void:
	var was_open := is_open()
	_hard_reset()
	if was_open:
		_cool = COOLDOWN


## H2 · 按 E：没在播 → 从头开腔；在播 → 停。
## 返回是否消费了这次按键（冷却中 / 不在提示态 → false，让 main.gd 走别的分支）。
func interact() -> bool:
	if is_open():
		close()
		return true
	if _state != State.PROMPT or _zone.is_empty():
		return false
	_start(_zone)
	return true


## 每帧步长。这个节点自己没有 `_process`，Godot 就不会给它算 process delta
## （`get_process_delta_time()` 恒为 0），所以直接量两次 update 之间的挂钟时间；
## headless 测试里没进树、或者一次卡顿超过 0.25s，都按 60fps 兜底。
func _dt() -> float:
	if not is_inside_tree():
		return 0.016
	var now := Time.get_ticks_usec()
	var d := 0.0
	if _t_prev_usec > 0:
		d = float(now - _t_prev_usec) / 1000000.0
	_t_prev_usec = now
	if d <= 0.0 or d > 0.25:
		return 0.016
	return d


## 逻辑上「正在说话」（LINE 或 WAIT）—— 提示行不算。
## H4/H5 旧断言只读这个；H3 起等价于 is_open()。
func is_showing() -> bool:
	return is_open()


## 提示行此刻是否亮着（测试 / 截图用）。
func is_prompting() -> bool:
	return _state == State.PROMPT


## H3 · 渲染口径：一次只画当前这一行。测试用它与 `_lines.size()` 对照，
## 证明「数据里有 4 行、画面上只有 1 行」。_draw_lines() 共用同一份下标表。
func drawn_line_count() -> int:
	return _visible_line_indices().size()


## H3 · 单行字幕框的高度（任务书 §5：PAD_Y*2 + LINE_H）。
func line_box_height() -> float:
	return PAD_Y * 2.0 + LINE_H


## 立刻收掉（切轴 / 切场景 / 世界停）：不走淡出，不读冷却。
func hide_now() -> void:
	_hard_reset()


## 当前正在播的那条 zone（测试/调试用；没在播返回空字典）。
func current_zone() -> Dictionary:
	if _inside_key == "":
		return {}
	var parts := _inside_key.split("|")
	if parts.size() != 2:
		return {}
	var arr: Array = _zones.get(parts[0], [])
	var idx := int(parts[1])
	if idx < 0 or idx >= arr.size():
		return {}
	return arr[idx]


# ---- 内部 -----------------------------------------------------------------

# 语言切换：autoload `L10n` 在 `-s` 单测里注册晚于编译，直接写全局名会
# `Compile Error: Identifier not found: L10n`（与 `Aud` 同一个坑）。
# 所以运行时按节点名找，找不到就回中文原文——绝不返回空串。
func _t(zh: String) -> String:
	var l10n := get_node_or_null("/root/L10n")
	if l10n == null and is_inside_tree():
		l10n = get_tree().root.get_node_or_null("L10n")
	if l10n == null:
		return zh
	return String(l10n.call("t", zh))


func _start(z: Dictionary) -> void:
	# 换 zone（冷却过了从另一头走进来）：先把上一路的配音掐掉，再从头开腔。
	_stop_voice()
	_lines = []
	for raw in (z["lines"] as Array):
		_lines.append(_t(String(raw)))
	_scene = String(z.get("scene", ""))
	_line_i = 0
	_line_t = 0.0
	_wait_t = 0.0
	_typewriter_done = false
	_alpha = 1.0
	_state = State.LINE
	_prompt_hold = false
	if is_inside_tree():
		queue_redraw()
	_emit_line(0)


## A1：开始出第 i 行 → 发一次 line_started（没有配音的 zone 不发）。
## `_voice_on` 保证「发过才开始停」，voice_stopped 不会空转也不会重复。
func _emit_line(i: int) -> void:
	if _scene == "" or i < 0 or i >= _lines.size():
		return
	_voice_on = true
	line_started.emit(_scene, i)


## A1：收场统一入口（幂等）。
func _stop_voice() -> void:
	if not _voice_on:
		return
	_voice_on = false
	voice_stopped.emit()


## 硬收：状态、台词、配音全清，不淡出。
func _hard_reset() -> void:
	_stop_voice()
	_state = State.IDLE
	_alpha = 0.0
	_lines = []
	_scene = ""
	_line_i = 0
	_line_t = 0.0
	_wait_t = 0.0
	_typewriter_done = false
	_inside_key = ""
	_zone = {}
	_prompt_hold = false
	_cool = 0.0
	if is_inside_tree():
		queue_redraw()


## 软收（走出半径 / 换 zone）：逻辑立刻关掉，画面留 0.25s 淡出。
## `_lines` / `_alpha` / `_prompt_hold` 保留给 _tick_visual 收尾。
func _soft_close() -> void:
	_stop_voice()
	_state = State.IDLE
	_typewriter_done = false
	_wait_t = 0.0


## 正常看完（推进过最后一行）：关闭，**不计冷却**。
func _finish() -> void:
	_hard_reset()


## 每帧推进逐字 / 等配音 / 淡入淡出。dt 从 tl 取不到就按 60fps 兜底。
func _tick_visual(dt: float) -> void:
	if dt <= 0.0:
		dt = 0.016
	if _cool > 0.0:
		_cool = maxf(0.0, _cool - dt)

	# 站在半径里、没在说、冷却也过了 → 亮提示（开腔仍然只走按 E）。
	if _state == State.IDLE and _inside_key != "" and _cool <= 0.0 \
			and not _zone.is_empty():
		_state = State.PROMPT

	if is_open():
		_alpha = move_toward(_alpha, 1.0, dt / FADE_TIME)
		_advance_lines(dt)
	elif _state == State.PROMPT:
		_prompt_hold = true
		_alpha = move_toward(_alpha, 1.0, dt / FADE_TIME)
	else:
		# 已离场但还在淡出：把语速也停在原地（不再往下出字）
		_alpha = move_toward(_alpha, 0.0, dt / FADE_TIME)
		if _alpha <= 0.002:
			_prompt_hold = false
			_lines = []
	if is_inside_tree():
		queue_redraw()


## H3 · 逐行推进：字出完 + 配音播完 → 停在 WAIT；F4 起非最后一行在 WAIT
## 停 `LINE_GAP` 秒后自动进下一行，最后一行仍等玩家按继续。
func _advance_lines(dt: float) -> void:
	if _state == State.WAIT:
		_tick_wait(dt)
		return
	if _state != State.LINE:
		return
	if _line_i >= _lines.size():
		return
	# 探针每帧都要问一次：它自己按帧推进（真播放器则是真实状态）。
	var voice_on := _line_voice_active()
	_line_t += dt
	if not _typewriter_done and _line_t >= LINE_TIME:
		_typewriter_done = true
	if _typewriter_done and not voice_on:
		_state = State.WAIT
		_wait_t = 0.0


## F4 · WAIT 计时：停够 `LINE_GAP` 就自动进下一行。
## **最后一行不在这里自动收**——保持「等空格/左键」的旧行为（任务书 §F4-3）。
## 玩家在 WAIT 期间按 advance() 走的是 advance() 里的同步分支，不经过这里，
## 所以停顿不会拖慢想快进的人（任务书 §F4-2）。
func _tick_wait(dt: float) -> void:
	if _line_i + 1 >= _lines.size():
		return
	_wait_t += dt
	if _wait_t >= LINE_GAP:
		_next_line()


## 进下一行（advance() 与 `_tick_wait` 共用的唯一入口，保证两条路语义一致）。
func _next_line() -> void:
	_line_i += 1
	_line_t = 0.0
	_wait_t = 0.0
	_typewriter_done = false
	_alpha = 1.0
	_state = State.LINE
	_emit_line(_line_i)
	if is_inside_tree():
		queue_redraw()


## 这一行的配音是否还在响。三道兜底（任务书 §2.2）：
##   ① 没有配音（scene=="" / 文件缺 / 探针没注入）→ false，退回 LINE_TIME；
##   ② 一行超过 VOICE_MAX=12s → false，强制往下走（防死锁）；
##   ③ 语音被掐断 → 探针返回 false，立刻往下走。
func _line_voice_active() -> bool:
	if _scene == "":
		return false
	if _line_t >= VOICE_MAX:
		return false
	if not _voice_probe.is_valid():
		return false
	return bool(_voice_probe.call())


## 帧 id + 玩家位置 → 命中的 zone（附 `_key`）；空字典 = 不在任何半径里。
func _zone_at(frame_id: String, pos: Vector2) -> Dictionary:
	var arr: Array = _zones.get(frame_id, [])
	var best: Dictionary = {}
	var best_d := INF
	for i in arr.size():
		var z: Dictionary = arr[i]
		var d: float = (z["at"] as Vector2).distance_to(pos)
		if d <= float(z["radius"]) and d < best_d:
			best_d = d
			var hit: Dictionary = (z as Dictionary).duplicate()
			hit["_key"] = "%s|%d" % [frame_id, i]
			best = hit
	return best


func _world_paused() -> bool:
	var p := get_parent()
	if p == null:
		return false
	var h = p.get("hud") if p.has_method("get") else null
	return h is Control and not (h as Control).visible


## 读 data/frames.json 的 "hearsay"（懒加载一次）。
## 不经过 FrameData：`frame_data.gd` 不在本线白名单里，而且它只解析 shapes/hotspots。
func _ensure_data() -> void:
	if _loaded:
		return
	_loaded = true
	var f := FileAccess.open(FRAMES_PATH, FileAccess.READ)
	if f == null:
		return
	var parsed = JSON.parse_string(f.get_as_text())
	f.close()
	if typeof(parsed) != TYPE_DICTIONARY:
		return
	for fr in (parsed as Dictionary).get("frames", []):
		var arr: Array = []
		for z in (fr as Dictionary).get("hearsay", []):
			var at: Array = (z as Dictionary).get("at", [0, 0])
			var lines: Array = []
			for ln in (z as Dictionary).get("lines", []):
				lines.append(String(ln))
			arr.append({
				"who": String((z as Dictionary).get("who", "")),
				# A1：zone 的语音场景 id（"a1_bang" … "a5_road"），缺了就不配音，字幕照常。
				"scene": String((z as Dictionary).get("scene", "")),
				"at": Vector2(float(at[0]), float(at[1])),
				"radius": float((z as Dictionary).get("radius", 72.0)),
				"lines": lines,
			})
		_zones[String((fr as Dictionary).get("id", ""))] = arr


# ---- 画 -------------------------------------------------------------------

func _draw() -> void:
	if _alpha <= 0.002:
		return
	if _prompt_hold or _state == State.PROMPT:
		_draw_prompt()
	elif not _lines.is_empty():
		_draw_lines()


## H3 · 一次只画**当前这一行**（任务书 §2、§5）。框高固定单行。
func _draw_lines() -> void:
	var idx := _visible_line_indices()
	if idx.is_empty():
		return
	var i := int(idx[0])
	var raw := String(_lines[i])
	var box_h := line_box_height()
	var r := Rect2(
		(size.x - BOX_W) * 0.5,
		size.y - BOTTOM_GAP - box_h,
		BOX_W, box_h)
	draw_rect(r, Color(COL_BG, COL_BG.a * _alpha), true)
	draw_rect(r, Color(COL_EDGE, COL_EDGE.a * _alpha), false, 1.0)

	var shown := raw
	if not _typewriter_done:
		# 逐字：这一行按已过时间露出前若干个字（等配音期间保持在整行）
		var frac: float = clampf(_line_t / LINE_TIME, 0.0, 1.0)
		shown = raw.substr(0, int(floor(float(raw.length()) * frac)))
	if shown != "":
		var col := COL_A if raw.begins_with("甲") else COL_B
		var y := r.position.y + PAD_Y + font.get_ascent(FONT_SIZE)
		draw_string(font, Vector2(r.position.x + PAD_X, y), shown,
			HORIZONTAL_ALIGNMENT_LEFT, -1, FONT_SIZE, Color(col, col.a * _alpha))

	# WAIT 态：右下角「▽ 空格 / 点击」（小字号、不闪烁）。
	# F4b：只有最后一行才画 —— 中间行 0.35s 是系统在走 LINE_GAP，不是等玩家。
	if hint_visible():
		var hw := font.get_string_size(CONTINUE_HINT,
			HORIZONTAL_ALIGNMENT_LEFT, -1, HINT_SIZE).x
		var hy := r.position.y + box_h - PAD_Y * 0.5 + font.get_ascent(HINT_SIZE) * 0.5
		draw_string(font, Vector2(r.position.x + BOX_W - PAD_X - hw, hy),
			CONTINUE_HINT, HORIZONTAL_ALIGNMENT_LEFT, -1, HINT_SIZE,
			Color(COL_B, COL_B.a * _alpha))


## F4b · 「▽ 空格 / 点击」只在**最后一行**的 WAIT 画。
## 中间行的 WAIT 是系统在走 LINE_GAP（会自动往下），不是等玩家按键 ——
## 画出来既每行闪一下，又误导玩家「这里要我按」。测试用 hint_visible() 读它。
func hint_visible() -> bool:
	return _state == State.WAIT and _is_last_line()


## 当前是不是最后一行（WAIT 时用来判「该不该等玩家」）。
func _is_last_line() -> bool:
	return _line_i + 1 >= _lines.size()


## 该画哪几行：只有当前行（数据里可以有 4 行，画面上永远 1 行）。
func _visible_line_indices() -> Array:
	if _lines.is_empty():
		return []
	return [clampi(_line_i, 0, _lines.size() - 1)]


## H2 · 提示行：和字幕块同一个底边、同一种配色，单行高度、按文字宽度收窄。
func _draw_prompt() -> void:
	var tw := font.get_string_size(PROMPT_TEXT, HORIZONTAL_ALIGNMENT_LEFT, -1, FONT_SIZE).x
	var w := minf(BOX_W, tw + PAD_X * 2.0)
	var box_h := line_box_height()
	var r := Rect2(
		(size.x - w) * 0.5,
		size.y - BOTTOM_GAP - box_h,
		w, box_h)
	draw_rect(r, Color(COL_BG, COL_BG.a * _alpha), true)
	draw_rect(r, Color(COL_EDGE, COL_EDGE.a * _alpha), false, 1.0)
	var y := r.position.y + PAD_Y + font.get_ascent(FONT_SIZE)
	draw_string(font, Vector2(r.position.x + PAD_X, y), PROMPT_TEXT,
		HORIZONTAL_ALIGNMENT_LEFT, -1, FONT_SIZE, Color(COL_B, COL_B.a * _alpha))