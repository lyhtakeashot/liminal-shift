extends SceneTree

## H3 · 旁听字幕门禁（docs/PROMPT-hearsay-v3-exec.md §7 H1–H9）。
##
## 跑法（任务书 §9）：
##   cmd /c "<godot> --headless --path . -s res://_mdtest/hearsay_check.gd > lab\_out_hear.txt 2>&1"
## 控制台是 GBK：本文件所有 print 只用英文关键词，中文会变乱码。
##
## 结构：
##   · H1–H3 / H5 / H7 / H8 用假 tl（挂不上树 ⇒ hearay._dt() 固定 0.016，可控、可复现）
##   · H4 / H6 必须用真 main 实例（要 player、要 Input），所以整份脚本走
##     call_deferred("_run") → await process_frame（等 Aud 等 autoload 注册）→ load main.tscn
##   · H9 读六套回归的落盘输出（lab/_h3_*.txt），文件缺失记 WARN 不算 FAIL
##   · V1 / V2 是 F4 句间停顿门禁（同样用假 tl + 按帧假配音，dt 恒 0.016）

const Timeline = preload("res://scripts/timeline.gd")
const Hearsay = preload("res://scripts/hearsay.gd")

const AXIS_SPACE := 0
const AXIS_TIME := 1

## 任务书 §3 的每行出字时长（Hearsay.LINE_TIME 的镜像；脚本常量跨脚本读不可靠，这里写死契约值）。
const LINE_TIME_WANT := 0.28
## F4 句间停顿的契约值（Hearsay.LINE_GAP 的镜像；同上，不跨脚本读常量）。
const LINE_GAP_WANT := 0.35
## 假 tl 挂不上树 ⇒ Hearsay._dt() 固定 0.016（见脚本头），帧数换算秒用它。
const FRAME_DT := 0.016

## 七条旁听 zone（task §7 H1 的样本面）：frame id + 圆心 + 半径。
## 2026-11-28 v6：改成从 data/frames.json 的 hearsay 条目现算 —— 整体右移 10 格后
## 写死的圆心坐标全部错位，而数据里的 at/radius 本来就是唯一真源。
var ZONES: Array = []


func _load_zones() -> void:
	var txt := FileAccess.get_file_as_string("res://data/frames.json")
	var d = JSON.parse_string(txt)
	if not (d is Dictionary):
		push_error("frames.json parse failed")
		return
	ZONES.clear()
	for f in (d as Dictionary).get("frames", []):
		var fd: Dictionary = f
		for h in fd.get("hearsay", []):
			var hd: Dictionary = h
			var at: Array = hd.get("at", [0, 0])
			ZONES.append({
				"id": String(fd.get("id", "")),
				"at": Vector2(float(at[0]), float(at[1])),
				"r": float(hd.get("radius", 72)),
			})

## H10（2026-11-29）：每个旁听 zone 旁边必须站着人。
## 2026-11-29 之前 a4_2001 东侧那条 zone 落在山体里、附近一个 NPC 都没有，
## 玩家会听到两个人吵架却看不见人（"有声无人"）。这条门禁就是为了不让它再回来：
## 「至少有一个同帧 NPC 落在 zone 圆心 radius + 1 格（32px）以内」。
func _h10() -> void:
	var txt := FileAccess.get_file_as_string("res://data/npc.json")
	var nd = JSON.parse_string(txt)
	if not (nd is Dictionary):
		_ok(false, "H10 data/npc.json parse failed")
		return
	var raw: Array = (nd as Dictionary).get("npcs", [])
	var by_frame := {}
	for e in raw:
		var ed: Dictionary = e
		var fid := String(ed.get("frame", ""))
		if not by_frame.has(fid):
			by_frame[fid] = []
		var pos: Array = ed.get("pos", [0, 0])
		(by_frame[fid] as Array).append(Vector2(float(pos[0]), float(pos[1])))
	var bad: Array = []
	for z in ZONES:
		var zd: Dictionary = z
		var fid := String(zd["id"])
		var at: Vector2 = zd["at"]
		var lim: float = float(zd["r"]) + 32.0
		var near := 0
		for p in (by_frame.get(fid, []) as Array):
			if (p as Vector2).distance_to(at) <= lim:
				near += 1
		if near == 0:
			bad.append("%s@%s" % [fid, str(at)])
	_ok(bad.is_empty(), "H10 every zone has a speaker nearby (zones=%d bad=%s)" % [ZONES.size(), str(bad)])

## 六套回归的落盘输出（H9 只读文件，不在这里重复跑）。
const SUITES := [
	{"name": "npc", "path": "res://lab/_h3_npc.txt", "done": "NPC_CHECK_DONE fails=0"},
	{"name": "sort", "path": "res://lab/_h3_sort.txt", "done": "SORT_CHECK_DONE fails=0"},
	{"name": "asset_draw", "path": "res://lab/_h3_asset.txt", "done": "ASSET_DRAW_CHECK_DONE fails=0"},
	{"name": "phasing", "path": "res://lab/_h3_phasing.txt", "done": "PHASING_CHECK_DONE fails=0"},
	{"name": "scene_bake", "path": "res://lab/_h3_bake.txt", "done": "SCENE_BAKE_CHECK_DONE fails=0"},
]

const GREYBOX_OUT := "res://lab/_h3_greybox.txt"

var fails := 0
var warns := 0


# ---- 替身 -----------------------------------------------------------------

class FakeFrame:
	var id: String = ""

	func _init(fid: String = "") -> void:
		id = fid


class FakeTl:
	var axis: int = 0
	var char_pos: Vector2 = Vector2.ZERO
	var frame_id: String = ""

	func _init(a: int, p: Vector2, fid: String) -> void:
		axis = a
		char_pos = p
		frame_id = fid

	func current() -> FakeFrame:
		return FakeFrame.new(frame_id)


## 按帧推进的假配音：arm(2.0) = 2 秒 = 125 次 playing() 调用（每次 0.016）。
class FakeVoice:
	var left := 0.0

	func arm(sec: float) -> void:
		left = sec

	func playing() -> bool:
		left -= 0.016
		return left > 0.0


## 信号记录器：line_started / voice_stopped 都记，可选顺手给假配音上发条。
class Wire:
	var voice: Array = []      # [[scene, line], ...]
	var lines: Array = []      # [line, ...]
	var stops := 0
	var fv = null              # FakeVoice（H5 用）

	func _on_line(scene: String, line: int) -> void:
		voice.append([scene, line])
		lines.append(line)
		if fv != null:
			fv.arm(2.0)

	func _on_stop() -> void:
		stops += 1


## 假 Main：hearsay._world_paused() 找 parent 的 `hud`，这里给一个可隐的 Control。
class StubHost extends Control:
	var hud: Control = null


# ---- 杂项 -----------------------------------------------------------------

func _ok(cond: bool, msg: String) -> bool:
	if cond:
		print("  PASS " + msg)
	else:
		fails += 1
		print("  FAIL " + msg)
	return cond


func _info(msg: String) -> void:
	print("  .. " + msg)


## 造一对「假 tl + 真 hearsay + 记录器」。zi = ZONES 下标。
## with_voice=true 时注入按帧推进的假配音探针（H5）。
func _rig(zi: int, with_voice: bool = false) -> Array:
	var z: Dictionary = ZONES[zi]
	var h := Hearsay.new()
	var tl := FakeTl.new(AXIS_SPACE, z["at"], z["id"])
	var w := Wire.new()
	if with_voice:
		var fv := FakeVoice.new()
		w.fv = fv
		h.set_voice_probe(Callable(fv, "playing"))
	h.line_started.connect(w._on_line)
	h.voice_stopped.connect(w._on_stop)
	return [h, tl, w]


## 抽一下常用字段（避免到处写 get）。
func _line_i(h) -> int:
	return int(h.get("_line_i"))


func _cool(h) -> float:
	return float(h.get("_cool"))


# ---- H1 ------------------------------------------------------------------

## 进半径只亮提示，不自动开腔（0 条 line_started / 不进入 LINE）。
func _h1() -> void:
	print("H1 enter radius -> PROMPT only, no auto start")
	var bad := 0
	for i in ZONES.size():
		var r := _rig(i)
		var h = r[0]
		var tl = r[1]
		var w = r[2]
		for k in 200:
			h.update(tl)
		var okz: bool = h.state_name() == "PROMPT" and not h.is_open() \
			and w.voice.size() == 0 and w.stops == 0
		if not okz:
			bad += 1
		_info("%s @%s state=%s open=%s line_started=%d" %
			[ZONES[i]["id"], str(ZONES[i]["at"]), h.state_name(),
			str(h.is_open()), w.voice.size()])
	_ok(bad == 0, "%d/%d zones PROMPT, 0 line_started (bad=%d)" % [ZONES.size(), ZONES.size(), bad] % bad)


# ---- H2 ------------------------------------------------------------------

## 一次只画一行：数据里 4 句，画面上永远 1 行；框高 = PAD_Y*2 + LINE_H = 52。
func _h2() -> void:
	print("H2 one line at a time")
	var bad := 0
	for i in ZONES.size():
		var r := _rig(i)
		var h = r[0]
		var tl = r[1]
		for k in 3:
			h.update(tl)
		var consumed: bool = h.interact()
		var n: int = (h.get("_lines") as Array).size()
		var drawn_line: int = h.drawn_line_count()
		var box_h: float = h.line_box_height()
		# 跑到本行说完（无配音 ⇒ 0.28s 后进 WAIT），确认 WAIT 下仍然只画 1 行
		for k in 300:
			h.update(tl)
		var wait_state: String = h.state_name()
		var drawn_wait: int = h.drawn_line_count()
		var okz: bool = consumed and n == 4 and drawn_line == 1 \
			and drawn_wait == 1 and wait_state == "WAIT" and is_equal_approx(box_h, 52.0)
		if not okz:
			bad += 1
		_info("%s lines=%d drawn=%d wait=%s drawn_wait=%d box_h=%.1f" %
			[ZONES[i]["id"], n, drawn_line, wait_state, drawn_wait, box_h])
	_ok(bad == 0, "%d/%d zones: data 4 lines, drawn 1, box_h 52 (bad=%d)" % [ZONES.size(), ZONES.size(), bad] % bad)


# ---- H3 ------------------------------------------------------------------

## advance() 的语义：LINE = 跳过本行进 WAIT；WAIT = 进下一行 / 收尾。
func _h3() -> void:
	print("H3 advance() semantics")
	var r := _rig(0)
	var h = r[0]
	var tl = r[1]
	var w = r[2]
	h.update(tl)
	h.interact()
	_ok(h.state_name() == "LINE" and _line_i(h) == 0 and w.voice.size() == 1,
		"after E: LINE(0), line_started=1")
	var r1: bool = h.advance()
	_ok(r1 and h.state_name() == "WAIT" and _line_i(h) == 0 and w.stops == 1,
		"advance in LINE(0) -> WAIT(0), voice_stopped=1")
	var t1: float = float(h.get("_line_t"))
	_ok(t1 >= LINE_TIME_WANT,
		"skipped line is fully typed at once (line_t=%.3f >= %.2f)" % [t1, LINE_TIME_WANT])
	var r2: bool = h.advance()
	_ok(r2 and h.state_name() == "LINE" and _line_i(h) == 1 and w.voice.size() == 2,
		"advance in WAIT(0) -> LINE(1), line_started 2nd")
	_ok(w.lines == [0, 1], "line_started sequence = %s" % str(w.lines))
	h.advance()
	_ok(h.state_name() == "WAIT" and _line_i(h) == 1 and w.stops == 2,
		"advance in LINE(1) -> WAIT(1), voice_stopped=2")


# ---- V1 / V2（F4 · 句间停顿） -------------------------------------------------

## V1 · 语音播完 → WAIT 停 LINE_GAP → 自动进下一行。
## 断言：相邻两行 line_started 的帧差 × 帧长 ≥ 上一行语音实测时长 + LINE_GAP。
## 假 tl 挂不上树 ⇒ dt 恒 0.016；假配音 arm(2.0) ⇒ 一句约 125 帧。
func _v1() -> void:
	print("V1 LINE_GAP pause between lines")
	var r := _rig(0, true)
	var h = r[0]
	var tl = r[1]
	var w = r[2]
	for k in 3:
		h.update(tl)
	h.interact()                    # LINE(0)：interact() 里同步发出第 0 条 line_started
	var start_frames: Array = [0]   # 每行 line_started 的帧号
	var wait_frames: Array = []     # 每行「语音播完 → 进 WAIT」的帧号
	var seen := 1
	var tick := 0
	var prev := "LINE"
	while tick < 4000:
		h.update(tl)
		tick += 1
		if w.voice.size() > seen:
			start_frames.append(tick)
			seen = w.voice.size()
		var st: String = h.state_name()
		if prev == "LINE" and st == "WAIT":
			wait_frames.append(tick)
		prev = st
		if start_frames.size() == 4 and st == "WAIT" and _line_i(h) == 3:
			break
	var bad := 0
	for k in range(1, start_frames.size()):
		var dt_frames := int(start_frames[k]) - int(start_frames[k - 1])
		var voice_frames := int(wait_frames[k - 1]) - int(start_frames[k - 1])
		var gap_frames := int(start_frames[k]) - int(wait_frames[k - 1])
		var dt_sec := float(dt_frames) * FRAME_DT
		var voice_sec := float(voice_frames) * FRAME_DT
		var gap_sec := float(gap_frames) * FRAME_DT
		# 允许 1 帧误差：假配音的 0.016 递减在浮点上可能多跑一帧。
		var okz: bool = dt_sec >= voice_sec + LINE_GAP_WANT - FRAME_DT \
			and gap_sec >= LINE_GAP_WANT - FRAME_DT
		if not okz:
			bad += 1
		_info("line %d->%d: delta=%.3fs voice=%.3fs gap=%.3fs (frames %d/%d/%d)" %
			[k - 1, k, dt_sec, voice_sec, gap_sec, dt_frames, voice_frames, gap_frames])
	_info("starts=%d voice_ends=%d state=%s i=%d open=%s" %
		[start_frames.size(), wait_frames.size(), h.state_name(), _line_i(h),
		str(h.is_open())])
	_ok(start_frames.size() == 4 and wait_frames.size() == 4,
		"4 lines auto-played to the end (4 starts / 4 voice ends)")
	_ok(bad == 0, "every delta >= previous voice + LINE_GAP (bad=%d)" % bad)
	_ok(h.state_name() == "WAIT" and h.is_open() and _line_i(h) == 3,
		"last line stays in WAIT, not auto-closed")


## V2 · WAIT 期手动 advance 仍立刻生效（同步调用，0 帧 < 1 帧）；
## 反证：不按键时同一行必须停满 LINE_GAP 才自己走。
func _v2() -> void:
	print("V2 manual advance in WAIT is instant")
	var r := _rig(0, true)
	var h = r[0]
	var tl = r[1]
	var w = r[2]
	for k in 3:
		h.update(tl)
	h.interact()
	var tick := 0
	while h.state_name() != "WAIT" and tick < 400:
		h.update(tl)
		tick += 1
	var before_voice: int = w.voice.size()
	var before_i: int = _line_i(h)
	var t_wait: float = float(h.get("_wait_t"))
	var ok_ret: bool = h.advance()          # 同一帧内直接推进，没有经过 update
	var after_voice: int = w.voice.size()
	var state: String = h.state_name()
	_info("wait_t=%.3fs before_i=%d -> state=%s i=%d line_started %d->%d frames=%d" %
		[t_wait, before_i, state, _line_i(h), before_voice, after_voice, 0])
	_ok(ok_ret and state == "LINE" and _line_i(h) == before_i + 1,
		"advance() in WAIT -> next line in the same call")
	_ok(after_voice == before_voice + 1, "next line_started fired synchronously")
	_ok(t_wait < LINE_GAP_WANT,
		"advanced before the pause elapsed (wait_t=%.3f < %.2f)" % [t_wait, LINE_GAP_WANT])

	# 反证：不按键 → WAIT 自己停满 LINE_GAP 才走
	var r2 := _rig(0, true)
	var h2 = r2[0]
	var tl2 = r2[1]
	for k in 3:
		h2.update(tl2)
	h2.interact()
	var f := 0
	while h2.state_name() != "WAIT" and f < 400:
		h2.update(tl2)
		f += 1
	var g := 0
	while h2.state_name() == "WAIT" and g < 400:
		h2.update(tl2)
		g += 1
	var auto_gap := float(g) * FRAME_DT
	_info("no-input auto advance after %.3fs (%d frames)" % [auto_gap, g])
	_ok(auto_gap >= LINE_GAP_WANT - FRAME_DT and auto_gap <= LINE_GAP_WANT + 0.05,
		"WAIT holds ~LINE_GAP without input (%.3fs)" % auto_gap)


## V3（F4b）· 「▽ 空格 / 点击」只在最后一行画：
## 中间行的 WAIT 是系统在走 LINE_GAP，不该闪提示。
func _v3() -> void:
	print("V3 continue hint only on the last line")
	var r := _rig(0)                 # 无配音：0.28s 后进 WAIT
	var h = r[0]
	var tl = r[1]
	for k in 3:
		h.update(tl)
	h.interact()
	var tick := 0
	while h.state_name() != "WAIT" and tick < 400:
		h.update(tl)
		tick += 1
	var mid_i: int = _line_i(h)
	var mid_hint: bool = bool(h.call("hint_visible"))
	_info("middle WAIT i=%d hint=%s (should be false)" % [mid_i, str(mid_hint)])
	_ok(h.state_name() == "WAIT" and mid_i == 0 and not mid_hint,
		"middle line WAIT: continue hint hidden")

	# 手动推进到最后一行（不等 LINE_GAP），再让它自己走进 WAIT
	var guard := 0
	while h.is_open() and _line_i(h) < 3 and guard < 400:
		if h.state_name() == "WAIT":
			h.advance()
		else:
			h.update(tl)
		guard += 1
	guard = 0
	while h.state_name() != "WAIT" and guard < 400:
		h.update(tl)
		guard += 1
	var last_hint: bool = bool(h.call("hint_visible"))
	_info("last WAIT i=%d hint=%s open=%s" %
		[_line_i(h), str(last_hint), str(h.is_open())])
	_ok(h.state_name() == "WAIT" and _line_i(h) == 3 and last_hint,
		"last line WAIT: continue hint visible")
	for k in 120:
		h.update(tl)
	_ok(bool(h.call("hint_visible")),
		"last line WAIT still shows the hint after 120 idle frames")


# ---- H4 ------------------------------------------------------------------

## 空格与左键等价：同一条判据函数、两条路径，推进后的 state/_line_i 完全一致。
func _h4(main: Node) -> void:
	print("H4 space == left click")
	var p_space: bool = bool(main.hearsay_continue_pressed(true, false, false))
	var p_click: bool = bool(main.hearsay_continue_pressed(false, true, false))
	var p_held: bool = bool(main.hearsay_continue_pressed(false, true, true))
	var p_idle: bool = bool(main.hearsay_continue_pressed(false, false, false))
	_ok(p_space and p_click and not p_held and not p_idle,
		"predicate: space=true click_edge=true held=false idle=false")

	var ra := _rig(0)
	var ha = ra[0]
	var ta = ra[1]
	var rb := _rig(0)
	var hb = rb[0]
	var tb = rb[1]
	ha.update(ta)
	ha.interact()
	hb.update(tb)
	hb.interact()
	# 路径 A 只走空格，路径 B 只走左键，同一步数、同一个判据函数
	if p_space:
		ha.advance()
	if p_click:
		hb.advance()
	var same1: bool = ha.state_name() == hb.state_name() and ha.state_name() == "WAIT" \
		and _line_i(ha) == _line_i(hb) and ha.drawn_line_count() == hb.drawn_line_count()
	_info("step1 space: %s/%d  click: %s/%d" %
		[ha.state_name(), _line_i(ha), hb.state_name(), _line_i(hb)])
	_ok(same1, "step1 (LINE->WAIT): identical state/i/drawn")

	if p_space:
		ha.advance()
	if p_click:
		hb.advance()
	var same2: bool = ha.state_name() == hb.state_name() and ha.state_name() == "LINE" \
		and _line_i(ha) == _line_i(hb) and _line_i(ha) == 1 \
		and is_equal_approx(float(ha.get("_line_t")), float(hb.get("_line_t")))
	_info("step2 space: %s/%d  click: %s/%d" %
		[ha.state_name(), _line_i(ha), hb.state_name(), _line_i(hb)])
	_ok(same2, "step2 (WAIT->LINE 1): identical state/i/line_t")


# ---- H5 ------------------------------------------------------------------

## 语音与字幕一一对应：i 序列 0,1,2,3，且下一行只在上一句配音播完后才出现（不重叠）。
func _h5() -> void:
	print("H5 voice <-> line, no overlap")
	var r := _rig(0, true)
	var h = r[0]
	var tl = r[1]
	var w = r[2]
	for k in 3:
		h.update(tl)
	h.interact()
	var stamps: Array = []     # 每句开腔时的 tick
	var seq: Array = []
	var seen := 0
	var ticks := 0
	while h.is_open() and ticks < 4000:
		while w.voice.size() > seen:
			stamps.append(ticks)
			seq.append(int(w.voice[seen][1]))
			seen += 1
		if h.state_name() == "WAIT":
			h.advance()
		else:
			h.update(tl)
		ticks += 1
	# 收尾时可能最后一拍才 emit
	while w.voice.size() > seen:
		stamps.append(ticks)
		seq.append(int(w.voice[seen][1]))
		seen += 1
	var deltas: Array = []
	for k in range(1, stamps.size()):
		deltas.append(int(stamps[k]) - int(stamps[k - 1]))
	var min_d := 999999
	for d in deltas:
		min_d = min(min_d, int(d))
	_info("seq=%s ticks=%s deltas=%s stops=%d closed=%s" %
		[str(seq), str(stamps), str(deltas), w.stops, str(not h.is_open())])
	_ok(seq == [0, 1, 2, 3], "line_started i sequence = 0,1,2,3")
	_ok(deltas.size() == 3 and min_d >= 100,
		"each next line waits for previous voice (min delta=%d frames >= 100)" % min_d)
	_ok(not h.is_open() and h.state_name() == "IDLE", "closed at the end (IDLE)")
	_ok(w.stops >= 1, "voice_stopped fired (%d)" % w.stops)


# ---- H6 ------------------------------------------------------------------

## 播放期间移动输入被丢弃：60 帧 WASD → player.position 位移 0；关掉后同一帧就放行。
func _h6(main: Node) -> void:
	print("H6 movement locked while playing")
	var tl = main.get("tl")
	var h = main.get("hearsay")
	var player = main.get("player")
	if tl == null or h == null or player == null:
		_ok(false, "main scene missing tl/hearsay/player")
		return
	# 不切帧（切帧会牵动 world_view/刷新），直接用「当前这一帧自带的第一个 zone」。
	var zid := String(tl.current().id)
	var zones: Array = (h.get("_zones") as Dictionary).get(zid, [])
	if zones.is_empty():
		_ok(false, "frame %s has no hearsay zone" % zid)
		return
	var at: Vector2 = zones[0]["at"]
	tl.char_pos = at
	player.position = tl.char_pos
	await _frames(4)
	_info("entered: state=%s open=%s pos=%s" % [h.state_name(), str(h.is_open()), str(player.position)])
	var started: bool = h.interact()
	var p0: Vector2 = player.position
	Input.action_press("move_left")
	Input.action_press("move_up")
	Input.action_press("move_right")
	Input.action_press("move_down")
	var open_frames := 0
	for k in 60:
		await process_frame
		if h.is_open():
			open_frames += 1
	var p1: Vector2 = player.position
	Input.action_release("move_left")
	Input.action_release("move_up")
	Input.action_release("move_right")
	Input.action_release("move_down")
	_info("started=%s p0=%s p1=%s open_frames=%d walking=%s" %
		[str(started), str(p0), str(p1), open_frames, str(player.walking)])
	_ok(started and p0 == p1, "60 frames of WASD during playback: displacement = 0")
	_ok(open_frames >= 50, "hearsay stayed open for the whole window (%d/60)" % open_frames)
	# 关掉后：同一帧的移动输入不被吞（player.walking 由 _process_space 置位）
	h.close()
	Input.action_press("move_right")
	var p2: Vector2 = player.position
	await _frames(4)
	var p3: Vector2 = player.position
	var walking: bool = bool(player.walking)
	Input.action_release("move_right")
	_info("after close: walking=%s moved=%.2fpx" % [str(walking), p2.distance_to(p3)])
	_ok(walking or p2 != p3, "movement input reaches player right after close")


func _frames(n: int) -> void:
	for k in n:
		await process_frame


# ---- H7 ------------------------------------------------------------------

## 最后一行 WAIT 再 advance → 关闭；正常看完不计冷却（_cool == 0）。
func _h7() -> void:
	print("H7 last line advance -> closed, no cooldown")
	var r := _rig(0)
	var h = r[0]
	var tl = r[1]
	var w = r[2]
	h.update(tl)
	h.interact()
	var guard := 0
	var last_ret := false
	while h.is_open() and guard < 4000:
		if h.state_name() == "WAIT":
			last_ret = h.advance()
		else:
			h.update(tl)
		guard += 1
	_info("state=%s open=%s line_i=%d cool=%.3f stops=%d last_ret=%s" %
		[h.state_name(), str(h.is_open()), _line_i(h), _cool(h), w.stops, str(last_ret)])
	_ok(not h.is_open() and h.state_name() == "IDLE", "closed after last WAIT")
	_ok(last_ret, "advance() returned true on the closing step")
	_ok(is_zero_approx(_cool(h)), "normal finish does not arm cooldown (cool=%.3f)" % _cool(h))
	_ok(w.lines == [0, 1, 2, 3] and w.stops >= 1,
		"4 lines started, voice_stopped fired (%d)" % w.stops)


# ---- H8 ------------------------------------------------------------------

## 走出半径 / 切轴 / 世界停 → 立刻关闭，且 voice_stopped 已经发生。
func _h8() -> void:
	print("H8 walk out / axis switch / world paused -> close immediately")

	# (a) 走出半径
	var ra := _rig(0)
	var ha = ra[0]
	var ta = ra[1]
	var wa = ra[2]
	ha.update(ta)
	ha.interact()
	ha.update(ta)
	ta.char_pos = ZONES[0]["at"] + Vector2(0, 900)
	ha.update(ta)
	_info("(a) state=%s open=%s stops=%d cool=%.2f" %
		[ha.state_name(), str(ha.is_open()), wa.stops, _cool(ha)])
	_ok(not ha.is_open() and ha.state_name() == "IDLE" and wa.stops == 1,
		"(a) walk out of radius -> closed + voice_stopped=1")

	# (b) 切到时间轴
	var rb := _rig(0)
	var hb = rb[0]
	var tb = rb[1]
	var wb = rb[2]
	hb.update(tb)
	hb.interact()
	tb.axis = AXIS_TIME
	hb.update(tb)
	_info("(b) state=%s open=%s stops=%d" % [hb.state_name(), str(hb.is_open()), wb.stops])
	_ok(not hb.is_open() and hb.state_name() == "IDLE" and wb.stops == 1,
		"(b) axis -> TIME -> closed + voice_stopped=1")

	# (c) 世界停（hud 藏起来 = 档案/书本/归档表开着）
	var host := StubHost.new()
	host.name = "H8Host"
	root.add_child(host)
	var hud := Control.new()
	host.add_child(hud)
	host.hud = hud
	hud.visible = true
	var hc := Hearsay.new()
	host.add_child(hc)
	var tc := FakeTl.new(AXIS_SPACE, ZONES[0]["at"], ZONES[0]["id"])
	var wc := Wire.new()
	hc.line_started.connect(wc._on_line)
	hc.voice_stopped.connect(wc._on_stop)
	hc.update(tc)
	hc.interact()
	var open_before: bool = hc.is_open()
	hud.visible = false
	hc.update(tc)
	_info("(c) open_before=%s state=%s open=%s stops=%d" %
		[str(open_before), hc.state_name(), str(hc.is_open()), wc.stops])
	_ok(open_before and not hc.is_open() and hc.state_name() == "IDLE" and wc.stops == 1,
		"(c) world paused -> closed + voice_stopped=1")
	host.queue_free()


# ---- H9 ------------------------------------------------------------------

## 六套回归全绿 + greybox 逐位不变（读各套件的落盘输出）。
func _h9() -> void:
	print("H9 regressions")
	for s in SUITES:
		var txt := _read(s["path"])
		if txt == "":
			warns += 1
			print("  WARN suite %s: output missing (%s)" % [s["name"], s["path"]])
			continue
		_ok(txt.find(String(s["done"])) >= 0, "suite %s: %s" % [s["name"], s["done"]])

	var g := _read(GREYBOX_OUT)
	if g == "":
		warns += 1
		print("  WARN greybox output missing (%s)" % GREYBOX_OUT)
		return
	_ok(_val_int(g, "\"standable\": ") == 15101,
		"greybox standable = %d (want 15101)" % _val_int(g, "\"standable\": "))
	_ok(_val_int(g, "\"to_a5\": ") == 13613,
		"greybox to_a5 = %d (want 13613)" % _val_int(g, "\"to_a5\": "))
	_ok(_nospace(_val_list(g, "\"blocked_at_step\": ")) == "[145,155,793,395]",
		"greybox blocked_at_step = %s (want [145,155,793,395])" %
		_nospace(_val_list(g, "\"blocked_at_step\": ")))
	var want_solids := ["solids=238 hotspots=10", "solids=299 hotspots=11",
		"solids=379 hotspots=13", "solids=649 hotspots=12", "solids=834 hotspots=8"]
	var bad := 0
	for w in want_solids:
		if g.find(String(w)) < 0:
			bad += 1
			print("  .. missing greybox line: %s" % w)
	_ok(bad == 0, "greybox solids/hotspots per frame unchanged (bad=%d)" % bad)
	_ok(g.find("REACH_OK=true") >= 0, "greybox REACH_OK=true")
	_ok(g.find("UNEXPLAINED_BLOCKS=0") >= 0, "greybox UNEXPLAINED_BLOCKS=0")


func _read(path: String) -> String:
	if not FileAccess.file_exists(path):
		return ""
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		return ""
	var t := f.get_as_text()
	f.close()
	return t


func _val_int(txt: String, key: String) -> int:
	var i := txt.find(key)
	if i < 0:
		return -999999
	var j := i + key.length()
	while j < txt.length() and txt.substr(j, 1) == " ":
		j += 1
	var s := ""
	while j < txt.length():
		var ch := txt.substr(j, 1)
		if ch < "0" or ch > "9":
			break
		s += ch
		j += 1
	if s == "":
		return -999999
	return int(s)


func _val_list(txt: String, key: String) -> String:
	var i := txt.find(key)
	if i < 0:
		return ""
	var j := i + key.length()
	var e := txt.find("]", j)
	if e < 0:
		return ""
	return txt.substr(j, e - j + 1)


func _nospace(s: String) -> String:
	return s.replace(" ", "")


# ---- 主流程 ---------------------------------------------------------------

func _initialize() -> void:
	_load_zones()
	call_deferred("_run")


func _run() -> void:
	# autoload（Aud 等）要等脚本编译完成后才注册；先让一帧过去再 load main.tscn。
	await process_frame
	await process_frame

	_h1()
	_h2()
	_h3()
	_v1()
	_v2()
	_v3()
	_h7()
	_h8()

	var ps = load("res://scenes/main.tscn")
	if ps == null:
		_ok(false, "main.tscn load failed")
	else:
		var main = ps.instantiate()
		root.add_child(main)
		await _frames(6)
		_h4(main)
		await _h6(main)
		main.queue_free()
		await _frames(2)

	_h5()
	_h10()
	_h9()

	print("HEARSAY_CHECK_DONE fails=%d warns=%d" % [fails, warns])
	quit(0 if fails == 0 else 1)