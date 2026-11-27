extends SceneTree

## H1 · 旁听字幕自检（`docs/PROMPT-hearsay-exec.md` §6 的 H1–H6 / H9）。
## H2（`docs/PROMPT-hearsay-v2-exec.md` §3）改了两处语义，本文件跟着改：
##   · **H4 → V1**：进半径不再自动开腔，只亮提示；按 E 才 `is_showing()`；
##     再按 E 停；走出半径闭麦。（旧断言「进半径就 showing」是旧语义，已翻面。）
##   · **V2 新增**：语音驱动节奏 —— 第 2 行必须等第 1 行配音播完才 `line_started`，
##     不允许 4 个信号在 1 秒内全发完；外加 12s 强制推进 / 无配音兜底 / 掐断即返回三条。
##
## 只读数据 + 纯逻辑，不建场景、不依赖窗口：`--headless` 可跑。
## 台词锚点（H3）**从 `docs/npc.md` §5.5 现场抽**，不是手抄 —— 手抄的锚点抄错了
## 等于没验；同时再跟 7 个 const 首行比一次（任务书要求「写成 const 锚点」）。

const Timeline = preload("res://scripts/timeline.gd")
const Hearsay = preload("res://scripts/hearsay.gd")
const EvidenceStore = preload("res://scripts/evidence_store.gd")

const FRAMES_PATH := "res://data/frames.json"
const NPC_PATH := "res://data/npc.json"
const NPC_MD := "res://docs/npc.md"

## 任务书 §3 的七条（顺序就是「A1×1 / A2×2 / A3×1 / A4×2 / A5×1」）：
## frame id / who / 圆心 / 半径 / docs/npc.md 里对应的小节标题前缀。
const ZONES := [
	{"frame": "a1_1926", "who": "坝上", "at": [464, 256], "r": 72,
		"header": "A1 · 1926 · 坝上"},
	{"frame": "a2_1951", "who": "老井边", "at": [2048, 832], "r": 72,
		"header": "A2 · 1951 · 老井边"},
	{"frame": "a2_1951", "who": "田边", "at": [4032, 512], "r": 72,
		"header": "A2 · 1951 · 田边"},
	{"frame": "a3_1976", "who": "田边", "at": [4032, 512], "r": 72,
		"header": "A3 · 1976 · 田边"},
	{"frame": "a4_2001", "who": "超市工地外", "at": [2816, 1184], "r": 72,
		"header": "A4 · 2001 · 超市工地外"},
	{"frame": "a4_2001", "who": "田边", "at": [4040, 512], "r": 72,
		"header": "A4 · 2001 · 田边"},
	{"frame": "a5_2026", "who": "路口", "at": [2048, 1664], "r": 96,
		"header": "A5 · 2026 · 路口"},
]

## H3 的 const 首行锚点（逐字抄 docs/npc.md §5.5 每段的第一句）。
const ANCHOR_FIRST := [
	"甲：沈家赔了三十块洋钿。",
	"甲：民国十五年那场大水，你还记得？",
	"甲：西头两户为地界打起来了。",
	"甲：老辈子的事，谁还记得。",
	"甲：这地基底下好像有东西。",
	"甲：邻村为水渠打人那事，你还记得？",
	"甲：这路口老塌。",
]

## H9：zone 圆心与「该帧两个 NPC 中点」的允许偏差（任务书 §6）。
const H9_TOL := 8.0
## H9 唯一例外：a4_2001 的田边那条现场没有 NPC（任务书 §3 的说明）。
const H9_EXCEPTION := {"frame": "a4_2001", "who": "田边"}

var fails := 0
var warns := 0
var _frame_ids: Array = []
var _hearsay: Dictionary = {}      # frame id -> Array[Dictionary]


## —— V2 用的替身（duck typing，不碰 autoload）——
## 假帧：hearsay 只读 `id`。
class FakeFrame:
	var id := ""


## 假时间轴：hearsay 只读 axis / char_pos / current().id。
## 不依赖 Timeline：`_dt()` 在没进树时恒为 0.016，所以帧数 = 秒数 / 0.016，
## 「4 秒配音」= 250 帧，断言可以直接用帧号差值写。
class FakeTl:
	var axis := 0
	var char_pos := Vector2.ZERO
	var frame_id := ""

	func current() -> FakeFrame:
		var f := FakeFrame.new()
		f.id = frame_id
		return f


## 假配音探针：armed 之后每被问一次消耗一步（0.016s），耗尽就返回 false。
## 真实 `Aud.is_voice_playing()` 用播放器状态；这里只要能「活 4 秒」。
class FakeVoice:
	var left := 0.0
	var calls := 0

	func arm(sec: float) -> void:
		left = sec

	func playing() -> bool:
		calls += 1
		if left <= 0.0:
			return false
		left = maxf(0.0, left - 0.016)
		return left > 0.0


func _init() -> void:
	var raw := _read_json(FRAMES_PATH)
	if raw.is_empty():
		print("FAIL 读不到 %s" % FRAMES_PATH)
		quit(1)
		return
	_frame_ids = []
	for fr in raw.get("frames", []):
		_frame_ids.append(String((fr as Dictionary).get("id", "")))
		_hearsay[_frame_ids[-1]] = (fr as Dictionary).get("hearsay", [])

	_h1()
	_h2()
	_h3()
	_h4()
	_h5()
	_h6()
	_h9()
	_x_cooldown()
	_v2_voice_paced()

	print("HEARSAY_CHECK_DONE fails=%d warns=%d" % [fails, warns])
	quit(0 if fails == 0 else 1)


func _ok(cond: bool, msg: String) -> void:
	if cond:
		print("  OK   %s" % msg)
	else:
		fails += 1
		print("  FAIL %s" % msg)


# --- H1 -------------------------------------------------------------------
func _h1() -> void:
	print("H1 七条全部就位（A1×1 / A2×2 / A3×1 / A4×2 / A5×1，每帧 hearsay 是数组）")
	var want := {"a1_1926": 1, "a2_1951": 2, "a3_1976": 1, "a4_2001": 2, "a5_2026": 1}
	var total := 0
	for fid in _frame_ids:
		var arr = _hearsay.get(fid)
		var n: int = (arr as Array).size() if arr is Array else -1
		total += maxi(n, 0)
		_ok(arr is Array and n == int(want.get(fid, -1)),
			"FRAME %s hearsay=%d（期望 %d）" % [fid, n, int(want.get(fid, -1))])
	_ok(total == 7, "合计 7 条（实际 %d）" % total)


# --- H2 -------------------------------------------------------------------
func _h2() -> void:
	print("H2 每条 3–4 行、每行 ≤ 24 字")
	var bad := 0
	for z in _all_zones():
		var lines: Array = z["lines"]
		if lines.size() < 3 or lines.size() > 4:
			bad += 1
			_ok(false, "%s/%s 行数 %d" % [z["frame"], z["who"], lines.size()])
		for ln in lines:
			var n := String(ln).length()
			if n > 24:
				bad += 1
				_ok(false, "%s/%s 行超 24 字（%d）：%s" % [z["frame"], z["who"], n, ln])
	_ok(bad == 0, "7 条全部 3–4 行且每行 ≤24 字（越界 %d 处）" % bad)


# --- H3 -------------------------------------------------------------------
func _h3() -> void:
	print("H3 逐字锚点：7 条首行 == docs/npc.md §5.5")
	var doc := _doc_blocks()
	_ok(doc.size() == 7, "docs/npc.md 抽出 7 段旁听（实际 %d）" % doc.size())
	for i in ZONES.size():
		var z := _zone_dict(i)
		var lines: Array = z["lines"]
		_ok(lines.size() > 0 and String(lines[0]) == String(ANCHOR_FIRST[i]),
			"锚点 %d 首行 == const：%s" % [i + 1, ANCHOR_FIRST[i]])
		var key := String(ZONES[i]["header"])
		var hit := ""
		for k in doc.keys():
			if String(k).begins_with(key):
				hit = String(k)
				break
		if hit != "":
			var dl: Array = doc[hit]
			_ok(dl == lines, "锚点 %d 整段 == docs/npc.md「%s」（%d 行）" % [i + 1, hit, dl.size()])
		else:
			warns += 1
			print("  WARN 文档里没找到小节 %s（跳过整段比对）" % key)


# --- H4 / V1 ---------------------------------------------------------------
## H2 新语义（旧断言「进半径就 _showing」已翻面，见文件头）：
## 进半径 → 只亮提示；按 E → 出声；再按 E → 停（提示回来）；走出半径 → 全灭。
func _h4() -> void:
	print("H4/V1 按键触发：进半径只给提示，按 E 才出声，再按 E 停，走出半径闭麦")
	var tl = Timeline.new()
	if not tl.load_frames():
		_ok(false, "load_frames 失败")
		return
	var h = Hearsay.new()
	for i in ZONES.size():
		var z: Dictionary = ZONES[i]
		tl.axis = Timeline.Axis.SPACE
		tl.index = _frame_index(String(z["frame"]))
		var at: Array = z["at"]
		var c := Vector2(float(at[0]), float(at[1]))
		tl.char_pos = c
		h.hide_now()
		h.update(tl)
		_ok(h.is_prompting() and not h.is_showing(),
			"%s / %s @ %s → 只提示「%s」，不开腔" % [z["frame"], z["who"], str(at),
				Hearsay.PROMPT_TEXT])
		# 按 E 开腔
		var took: bool = h.interact()
		h.update(tl)
		_ok(took and h.is_showing() and not h.is_prompting(),
			"%s / %s → 按 E 后 is_showing()==true" % [z["frame"], z["who"]])
		# 再按 E 停：还站在半径里 ⇒ 提示立刻回来
		var took2: bool = h.interact()
		h.update(tl)
		_ok(took2 and not h.is_showing() and h.is_prompting(),
			"%s / %s → 再按 E 后 is_showing()==false（下一帧提示再亮）" % [z["frame"], z["who"]])
		h.update(tl)
		_ok(h.is_prompting(), "%s / %s → 停播后仍站在半径里，提示重新亮" % [z["frame"], z["who"]])
		# 走出半径 → 立刻「听不见」，提示也灭
		tl.char_pos = c + Vector2(0, 400)
		h.update(tl)
		_ok(not h.is_showing() and not h.is_prompting(),
			"%s / %s → 走出半径后 is_showing()==false 且提示灭" % [z["frame"], z["who"]])
	# 判定只看距离，不看可达性（圆心可能压在井台/槐树上）
	_ok(true, "判定用「距离 ≤ r」，不要求圆心可达（V1 瞬移是测试手段）")
	h.free()


# --- H5 -------------------------------------------------------------------
func _h5() -> void:
	print("H5 时间轴不触发：tl.axis = TIME 时 is_showing() == false（5 帧都验）")
	var tl = Timeline.new()
	if not tl.load_frames():
		_ok(false, "load_frames 失败")
		return
	var h = Hearsay.new()
	for i in _frame_ids.size():
		tl.axis = Timeline.Axis.TIME
		tl.index = i
		# 用该帧自己的 zone 圆心（没有就退回起点），保证「人在耳朵边」也只因轴不对而闭麦
		var at: Array = [0, 0]
		var arr: Array = _hearsay.get(_frame_ids[i], [])
		if arr.size() > 0:
			at = (arr[0] as Dictionary).get("at", [0, 0])
		tl.char_pos = Vector2(float(at[0]), float(at[1]))
		h.hide_now()
		h.update(tl)
		# 时间轴里连提示都不该有（H2：提示只在空间轴）
		_ok(not h.is_showing() and not h.is_prompting(),
			"FRAME[%d] %s axis=TIME → 不出声也不提示" % [i, _frame_ids[i]])
	h.free()


# --- H6 -------------------------------------------------------------------
func _h6() -> void:
	print("H6 不进归档表：触发前后 EvidenceArchive 条目数不变")
	var tl = Timeline.new()
	if not tl.load_frames():
		_ok(false, "load_frames 失败")
		return
	var h = Hearsay.new()
	var before := EvidenceStore.count()
	var obs_before := EvidenceStore.observation_count()
	for i in ZONES.size():
		var z: Dictionary = ZONES[i]
		tl.axis = Timeline.Axis.SPACE
		tl.index = _frame_index(String(z["frame"]))
		var at: Array = z["at"]
		tl.char_pos = Vector2(float(at[0]), float(at[1]))
		h.hide_now()
		h.update(tl)
		# H2：先按 E 让它真的开腔，再停留到 4 行全部出完（无配音时 ≈1.12s）
		h.interact()
		for _k in 300:
			h.update(tl)
	var after := EvidenceStore.count()
	var obs_after := EvidenceStore.observation_count()
	_ok(after == before, "卡片数 %d → %d（不变）" % [before, after])
	_ok(obs_after == obs_before, "观察数 %d → %d（不变）" % [obs_before, obs_after])
	h.free()


# --- H9 -------------------------------------------------------------------
func _h9() -> void:
	print("H9 zone 跟着 NPC 走：6 条有载体的 zone 与「同帧两人中点」距离 ≤ 8px")
	var npc := _read_json(NPC_PATH)
	if npc.is_empty():
		_ok(false, "读不到 %s" % NPC_PATH)
		return
	var by_frame := {}
	for row in npc.get("npcs", []):
		var r: Dictionary = row
		var fid := String(r.get("frame", ""))
		var p: Array = r.get("pos", [0, 0])
		if not by_frame.has(fid):
			by_frame[fid] = []
		(by_frame[fid] as Array).append(Vector2(float(p[0]), float(p[1])))

	var off_list: Array = []
	for i in ZONES.size():
		var z: Dictionary = ZONES[i]
		var fid := String(z["frame"])
		var at: Array = z["at"]
		var c := Vector2(float(at[0]), float(at[1]))
		var pts: Array = by_frame.get(fid, [])
		var best := INF
		for a in pts.size():
			for b in range(a + 1, pts.size()):
				var mid: Vector2 = ((pts[a] as Vector2) + (pts[b] as Vector2)) * 0.5
				best = minf(best, mid.distance_to(c))
		var is_exc := String(z["frame"]) == String(H9_EXCEPTION["frame"]) \
			and String(z["who"]) == String(H9_EXCEPTION["who"])
		if best <= H9_TOL:
			_ok(true, "%d %s/%s 中点差 %.1fpx ≤ %.0f" % [i + 1, fid, z["who"], best, H9_TOL])
		else:
			off_list.append({"i": i + 1, "frame": fid, "who": String(z["who"]),
				"d": best, "exc": is_exc})

	_ok(off_list.size() == 1, "超标 zone 恰好 1 条（实际 %d）" % off_list.size())
	if off_list.size() == 1:
		var o: Dictionary = off_list[0]
		_ok(bool(o["exc"]),
			"唯一超标的是例外（%d %s/%s，差 %.1fpx：现场没有 NPC）" %
			[int(o["i"]), String(o["frame"]), String(o["who"]), float(o["d"])])


# --- 额外（不计入 H，做参考）-----------------------------------------------
func _x_cooldown() -> void:
	print("X  冷却与边界（参考项，不计 H；H2 起「进去不会自动响」）")
	var tl = Timeline.new()
	if not tl.load_frames():
		return
	var h = Hearsay.new()
	var fired: Array = []
	h.line_started.connect(func(_s, i): fired.append(i))
	var z: Dictionary = ZONES[0]
	tl.axis = Timeline.Axis.SPACE
	tl.index = _frame_index(String(z["frame"]))
	var at: Array = z["at"]
	var c := Vector2(float(at[0]), float(at[1]))
	tl.char_pos = c
	h.update(tl)
	_ok(not h.is_showing() and h.is_prompting(), "X1 进半径只有提示，不自动开腔")
	_ok(h.interact(), "X1 按 E 被旁听消费")
	h.update(tl)
	_ok(h.is_showing() and fired.size() == 1, "X1 按 E 后开腔并立刻发第 1 行（fired=%d）" % fired.size())
	# 走出半径：立刻「听不见」
	tl.char_pos = c + Vector2(0, 400)
	h.update(tl)
	_ok(not h.is_showing() and not h.is_prompting(), "X2 走出半径立刻 is_showing()==false（画面随后 0.25s 淡出）")
	# 冷却期内走回：不提示、按 E 也不响
	tl.char_pos = c
	h.update(tl)
	_ok(not h.is_showing() and not h.is_prompting(), "X3 冷却 1.5s 内走回不提示")
	_ok(not h.interact(), "X3 冷却中按 E 不被消费（返回 false）")
	# 原地站够冷却时长：不会自己响，但提示回来（H2：唯一开腔途径是按 E）
	for _k in 120:
		h.update(tl)
	_ok(not h.is_showing() and h.is_prompting(),
		"X4 站在里面等冷却过完仍不自动响（提示亮，fired=%d）" % fired.size())
	_ok(h.interact(), "X4 冷却过后按 E 可以听")
	# 再走一次完整的「在播 → 走出 → 冷却 → 走进」
	tl.char_pos = c + Vector2(0, 400)
	h.update(tl)                      # 边听边走：这里才真正开始计冷却
	tl.char_pos = c
	h.update(tl)
	_ok(not h.is_showing() and not h.is_prompting(), "X5 冷却中（1.5s 内）走回：不提示、按 E 无效")
	for _k in 100:                    # 1.6s，冷却过完
		h.update(tl)
	_ok(not h.is_showing() and h.is_prompting(), "X5 冷却过完只亮提示，仍不自动响")
	_ok(h.interact(), "X5 冷却过完按 E 重播成功")
	h.update(tl)
	_ok(h.is_showing(), "X5 重播后 is_showing()==true")
	# 切到时间轴立刻闭麦（提示也灭）
	tl.axis = Timeline.Axis.TIME
	h.update(tl)
	_ok(not h.is_showing() and not h.is_prompting(), "X6 切时间轴立刻闭麦")
	h.free()


# --- V2 -------------------------------------------------------------------
## 语音驱动节奏（任务书 §3 V2）：一句 4s 配音，4 行台词必须**每 4s 才发一个**
## `line_started`，不允许 4 个信号在 1 秒内全发完。
## 帧号口径：测试里不在树，`_dt()` 恒为 0.016 ⇒ 1s = 62.5 帧，4s = 250 帧。
const V2_TICK := 0.016
var _v2_ticks := 0
var _v2_events: Array = []
var _v2_arm := 0.0                 # 每来新的一行，替身要不要重新上满 4s

func _v2_reset(arm_sec: float) -> void:
	_v2_ticks = 0
	_v2_events = []
	_v2_arm = arm_sec

func _v2_on_line(_scene: String, line: int, fv: FakeVoice) -> void:
	_v2_events.append({"t": _v2_ticks, "line": line})
	if _v2_arm > 0.0:
		fv.arm(_v2_arm)

func _v2_deltas() -> Array:
	var out: Array = []
	for i in range(1, _v2_events.size()):
		out.append(int(_v2_events[i]["t"]) - int(_v2_events[i - 1]["t"]))
	return out

func _v2_voice_paced() -> void:
	print("V2 语音驱动节奏：第 N+1 行必须等第 N 行配音播完（4s 配音 = 250 帧）")
	var tl := FakeTl.new()
	tl.frame_id = "a1_1926"
	tl.char_pos = Vector2(464, 256)       # ZONES[0] 圆心

	# V2-1 每行 4s 配音 → 4 行的发射时刻应间隔 ≈250 帧
	var fv := FakeVoice.new()
	_v2_reset(4.0)
	var h = Hearsay.new()
	h.set_voice_probe(Callable(fv, "playing"))
	h.line_started.connect(Callable(self, "_v2_on_line").bind(fv))
	h.update(tl)
	h.interact()
	fv.arm(4.0)
	for i in 1000:
		_v2_ticks += 1
		h.update(tl)
	var lines: Array = []
	for e in _v2_events:
		lines.append(int(e["line"]))
	var d := _v2_deltas()
	var span := int(_v2_events[-1]["t"]) - int(_v2_events[0]["t"]) if _v2_events.size() > 0 else -1
	print("  V2-1 events=%s deltas=%s span=%d frames" % [str(lines), str(d), span])
	_ok(lines == [0, 1, 2, 3], "V2-1 四行依次发出：%s" % str(lines))
	_ok(d.size() == 3 and int(d[0]) >= 240 and int(d[1]) >= 240 and int(d[2]) >= 240,
		"V2-1 相邻两行间隔都 ≥4s（240 帧）：%s" % str(d))
	_ok(span >= 720, "V2 第 4 行在第 1 行之后 ≥11.5s 才出（span=%d 帧）；旧 bug 是 4 行 <1s 全发完" % span)
	_ok(span >= 63, "V2 没有出现「4 个 line_started 在 1 秒内全发完」（span=%d 帧 > 62）" % span)
	h.free()

	# V2-2 配音永不结束 → 12s 强制往下走（防死锁）
	var fv2 := FakeVoice.new()
	_v2_reset(0.0)
	var h2 = Hearsay.new()
	h2.set_voice_probe(Callable(fv2, "playing"))
	h2.line_started.connect(Callable(self, "_v2_on_line").bind(fv2))
	h2.update(tl)
	h2.interact()
	fv2.arm(9999.0)
	for i in 800:
		_v2_ticks += 1
		h2.update(tl)
	var d2 := _v2_deltas()
	print("  V2-2 events=%d deltas=%s (VOICE_MAX=%.0fs=750 帧)" % [_v2_events.size(), str(d2), Hearsay.VOICE_MAX])
	_ok(_v2_events.size() >= 2 and d2.size() >= 1 and int(d2[0]) >= 730 and int(d2[0]) <= 780,
		"V2-2 单行配音超过 12s 被强制推进（第 2 行在第 %s 帧）" % str(d2))
	h2.free()

	# V2-3 没有配音（探针未注入 / scene==""）→ 退回 0.28s（≈18 帧）
	_v2_reset(0.0)
	var h3 = Hearsay.new()
	h3.line_started.connect(Callable(self, "_v2_on_line").bind(FakeVoice.new()))
	h3.update(tl)
	h3.interact()
	for i in 100:
		_v2_ticks += 1
		h3.update(tl)
	var d3 := _v2_deltas()
	print("  V2-3 events=%d deltas=%s (LINE_TIME=0.28s=17.5 帧)" % [_v2_events.size(), str(d3)])
	_ok(_v2_events.size() == 4 and d3.size() == 3 \
		and int(d3[0]) >= 15 and int(d3[0]) <= 21,
		"V2-3 无配音时退回 LINE_TIME=0.28s：deltas=%s" % str(d3))
	h3.free()

	# V2-4 配音被掐断 → 立刻返回 false（不卡死在本行）
	var fv4 := FakeVoice.new()
	_v2_reset(0.0)
	var h4 = Hearsay.new()
	h4.set_voice_probe(Callable(fv4, "playing"))
	h4.line_started.connect(Callable(self, "_v2_on_line").bind(fv4))
	h4.update(tl)
	h4.interact()
	fv4.arm(4.0)
	for i in 60:
		_v2_ticks += 1
		if i == 40:
			fv4.arm(0.0)          # 第 40 帧把配音掐掉
		h4.update(tl)
	var d4 := _v2_deltas()
	print("  V2-4 events=%d deltas=%s（第 40 帧掐断）" % [_v2_events.size(), str(d4)])
	_ok(d4.size() >= 1 and int(d4[0]) >= 35 and int(d4[0]) <= 45,
		"V2-4 语音被掐断后立刻出下一行（间隔 %s 帧，不是等满 250）" % str(d4))
	h4.free()


# --- 工具 -----------------------------------------------------------------

func _zone_dict(i: int) -> Dictionary:
	var z: Dictionary = ZONES[i]
	var fid := String(z["frame"])
	var arr: Array = _hearsay.get(fid, [])
	for e in arr:
		if String((e as Dictionary).get("who", "")) == String(z["who"]):
			var out: Dictionary = (e as Dictionary).duplicate()
			out["frame"] = fid
			return out
	# 同一帧两条同 who 时按顺序取（本项目没有这种情况，兜底防崩）
	var fallback: Dictionary = (arr[0] as Dictionary).duplicate() if arr.size() > 0 else {}
	fallback["frame"] = fid
	return fallback


func _all_zones() -> Array:
	var out: Array = []
	for i in ZONES.size():
		out.append(_zone_dict(i))
	return out


func _frame_index(fid: String) -> int:
	var i := _frame_ids.find(fid)
	return i if i >= 0 else 0


func _read_json(path: String) -> Dictionary:
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		return {}
	var parsed = JSON.parse_string(f.get_as_text())
	f.close()
	return parsed if typeof(parsed) == TYPE_DICTIONARY else {}


## 从 docs/npc.md §5.5 抽 {小节标题: [甲/乙 开头的台词行]}。
func _doc_blocks() -> Dictionary:
	var f := FileAccess.open(NPC_MD, FileAccess.READ)
	if f == null:
		return {}
	var text := f.get_as_text()
	f.close()
	var out := {}
	var cur := ""
	var in_fence := false
	var started := false
	for ln in text.split("\n"):
		var line := String(ln)
		if line.begins_with("### 5.5"):
			started = true
			continue
		if not started:
			continue
		if line.begins_with("#### "):
			cur = line.substr(5).strip_edges()
			in_fence = false
			out[cur] = []
			continue
		if line.strip_edges().begins_with("```"):
			in_fence = not in_fence
			continue
		if in_fence and cur != "" and (line.begins_with("甲：") or line.begins_with("乙：")):
			(out[cur] as Array).append(line)
	return out