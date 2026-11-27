extends Control

## H1/H2 · 旁听字幕：走到村里的某个地方，听见两个人说话。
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
## 逐字出：一行约 0.28s 出完。**H2 起节奏由语音驱动**：这一行的配音播完才出下一行
## （`docs/PROMPT-hearsay-v2-exec.md` §2.2）。没配音的行退回 0.28s；一行最多等 12s。
## 全出完后保持显示，不自动消失。走出半径 0.25s 淡出；冷却 1.5s（走出再走进才重新可听）。
##
## 取字体走 `hud.gd` 的路子（`ThemeDB.fallback_font`）——**不许 new FontFile**：
## 项目没带字体资源，自造一个会把中文全画成方块。

const Timeline = preload("res://scripts/timeline.gd")

const FRAMES_PATH := "res://data/frames.json"

## —— A1 · 语音接线（任务书 §2.3）——
## 每**开始**显示一行就发一次：`line` 是行下标 0..3，和 `assets/audio/voice/<scene>_<line>.wav` 一对一。
## 本文件不直接调 `Aud`：`-s` 单测（hearsay_check）在 autoload 注册之前就 preload 本文件，
## 写 autoload 全局名会 `Identifier not found: Aud` 直接编译失败。发声由 main.gd 接信号去做。
signal line_started(scene: String, line: int)
## 收场（走出半径 / 切轴 / 世界停 / 换 zone / 再按 E）→ 语音必须跟着停。
signal voice_stopped()

## —— 版式（1280×720 口径；宽度按字幕块自己的 size 居中）——
const BOX_W := 520.0        # 任务书 §4：宽约 520px
const LINE_H := 28.0
const PAD_X := 16.0
const PAD_Y := 12.0
const FONT_SIZE := 20
const BOTTOM_GAP := 40.0    # 字幕块下沿离屏幕底边的距离

## —— 节奏 ——
const LINE_TIME := 0.28     # 每行出完耗时（不是每字）；没配音的行就按这个往下走
const FADE_TIME := 0.25     # 走出半径的淡出
const COOLDOWN := 1.5       # 再走进才重播
## 单行配音最长等多久。配音探针异常（永远返回 true / 播放器卡住）时强制往下走，
## 否则最后一行会把自己钉死在这一行 —— 这是任务书 §2.2 明确要求的兜底。
const VOICE_MAX := 12.0

## —— 提示行（H2：进半径只在字幕块的同一位置显示这一行）——
const PROMPT_TEXT := "〔有人在说话〕按 E 听"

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

var _lines: Array = []          # 正在播的这一条的台词（String）
var _scene := ""                # 正在播的这一条的语音场景 id（"" = 没有配音）
var _voice_on := false          # 当前是否已发过 line_started 且还没停（防重复 voice_stopped）
var _inside_key := ""           # 当前所在的 zone 标识（"" = 不在任何 zone 里）
var _zone: Dictionary = {}      # 当前所在 zone 的完整字典（按 E 开腔时用）
var _line_i := 0                # 已经出完的行数（= 正在逐字的那一行下标）
var _line_t := 0.0              # 当前这一行已过的时间（含等配音的时间）
var _alpha := 0.0               # 当前不透明度（淡入/淡出都靠它）
var _showing := false           # 逻辑上是否正在「说话」= 逐行出字中（H4/H5 只读这个）
var _prompt := false            # 提示行此刻是否该显示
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
		# `_inside_key` 一律清掉 —— 冷却期间走出去了，回来才算「重新走进」。
		if _showing:
			_showing = false
			_cool = COOLDOWN
		# A1：走出半径必须掐掉配音（画面淡出，声音不停就串到下一处了）。
		_stop_voice()
		_inside_key = ""
		_zone = {}
		_tick_visual(_dt())
		return

	# H2：走进半径**只登记位置 + 显示提示**，绝不自动开腔（开腔要等按 E）。
	_inside_key = String(z["_key"])
	_zone = z
	_tick_visual(_dt())


## H2 · main.gd 的 E 分发先问这一句：这次按键是不是该归旁听。
## 在播（再按 E 停）或提示亮着（按 E 开腔）都算。
func wants_interact() -> bool:
	return _showing or _prompt


## H2 · 按 E：没在播 → 从头开腔；在播 → 停（等价 hide_now）。
## 返回是否消费了这次按键（冷却中 / 不在半径里 → false，让 main.gd 走别的分支）。
func interact() -> bool:
	if _showing:
		hide_now()
		return true
	if not _prompt or _zone.is_empty():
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


## 正在「说话」（逐字 + 配音）与否 —— 提示行不算。
func is_showing() -> bool:
	return _showing


## 提示行此刻是否亮着（测试 / 截图用）。
func is_prompting() -> bool:
	return _prompt


## 立刻收掉（再按 E / 切轴 / 切场景 / 世界停都走这里）：不走淡出，不读冷却。
func hide_now() -> void:
	# A1：切轴 / 世界停 / 换帧 / 再按 E 这几种收场都得掐掉配音（幂等，没在响不会重复发信号）。
	_stop_voice()
	_showing = false
	_alpha = 0.0
	_lines = []
	_scene = ""
	_line_i = 0
	_line_t = 0.0
	_inside_key = ""
	_zone = {}
	_prompt = false
	_prompt_hold = false
	_cool = 0.0
	if is_inside_tree():
		queue_redraw()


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

func _start(z: Dictionary) -> void:
	# 换 zone（冷却过了从另一头走进来）：先把上一路的配音掐掉，再从头开腔。
	_stop_voice()
	_lines = (z["lines"] as Array).duplicate()
	_scene = String(z.get("scene", ""))
	_line_i = 0
	_line_t = 0.0
	_alpha = 1.0
	_showing = true
	_prompt = false
	_prompt_hold = false
	_emit_line(0)
	if is_inside_tree():
		queue_redraw()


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


## 每帧推进逐字 / 等配音 / 淡入淡出。dt 从 tl 取不到就按 60fps 兜底。
func _tick_visual(dt: float) -> void:
	if dt <= 0.0:
		dt = 0.016
	if _cool > 0.0:
		_cool = maxf(0.0, _cool - dt)

	# 提示行：站在半径里、没在说、冷却也过了 → 亮。
	_prompt = _inside_key != "" and not _showing and _cool <= 0.0 \
		and not _zone.is_empty()

	if _showing:
		_alpha = move_toward(_alpha, 1.0, dt / FADE_TIME)
		_advance_lines(dt)
	elif _prompt:
		_prompt_hold = true
		_alpha = move_toward(_alpha, 1.0, dt / FADE_TIME)
	else:
		# 已离场但还在淡出：把语速也停在原地（不再往下出字）
		_alpha = move_toward(_alpha, 0.0, dt / FADE_TIME)
		if _alpha <= 0.002:
			_prompt_hold = false
	if is_inside_tree():
		queue_redraw()


## H2 · 逐行推进（语音驱动）：这一行「字出完了」且「配音也播完了」才出下一行。
func _advance_lines(dt: float) -> void:
	if _line_i >= _lines.size():
		return
	# 探针每帧都要问一次：它自己按帧推进（真播放器则是真实状态）。
	var voice_on := _line_voice_active()
	_line_t += dt
	if _line_t < LINE_TIME:
		return                      # 这一行还没逐字出完
	if voice_on:
		return                      # 逐字完了，但配音还在响 → 等它
	_line_t = 0.0
	_line_i += 1
	_emit_line(_line_i)             # 出界/最后一行时 _emit_line 自己会 return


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
	if not _lines.is_empty():
		_draw_lines()
	elif _prompt_hold:
		_draw_prompt()


func _draw_lines() -> void:
	var n := _lines.size()
	var box_h := PAD_Y * 2.0 + LINE_H * float(n)
	var r := Rect2(
		(size.x - BOX_W) * 0.5,
		size.y - BOTTOM_GAP - box_h,
		BOX_W, box_h)
	draw_rect(r, Color(COL_BG, COL_BG.a * _alpha), true)
	draw_rect(r, Color(COL_EDGE, COL_EDGE.a * _alpha), false, 1.0)

	for i in n:
		var raw := String(_lines[i])
		if i > _line_i:
			break
		var shown := raw
		if i == _line_i and _line_i < n:
			# 逐字：这一行按已过时间露出前若干个字（等配音期间保持在整行）
			var frac: float = clampf(_line_t / LINE_TIME, 0.0, 1.0)
			shown = raw.substr(0, int(floor(float(raw.length()) * frac)))
		if shown == "":
			continue
		var col := COL_A if raw.begins_with("甲") else COL_B
		var y := r.position.y + PAD_Y + LINE_H * float(i) + font.get_ascent(FONT_SIZE)
		draw_string(font, Vector2(r.position.x + PAD_X, y), shown,
			HORIZONTAL_ALIGNMENT_LEFT, -1, FONT_SIZE, Color(col, col.a * _alpha))


## H2 · 提示行：和字幕块同一个底边、同一种配色，单行高度、按文字宽度收窄。
func _draw_prompt() -> void:
	var tw := font.get_string_size(PROMPT_TEXT, HORIZONTAL_ALIGNMENT_LEFT, -1, FONT_SIZE).x
	var w := minf(BOX_W, tw + PAD_X * 2.0)
	var box_h := PAD_Y * 2.0 + LINE_H
	var r := Rect2(
		(size.x - w) * 0.5,
		size.y - BOTTOM_GAP - box_h,
		w, box_h)
	draw_rect(r, Color(COL_BG, COL_BG.a * _alpha), true)
	draw_rect(r, Color(COL_EDGE, COL_EDGE.a * _alpha), false, 1.0)
	var y := r.position.y + PAD_Y + font.get_ascent(FONT_SIZE)
	draw_string(font, Vector2(r.position.x + PAD_X, y), PROMPT_TEXT,
		HORIZONTAL_ALIGNMENT_LEFT, -1, FONT_SIZE, Color(COL_B, COL_B.a * _alpha))