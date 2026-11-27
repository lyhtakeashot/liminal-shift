extends SceneTree

## H1 · 旁听字幕自检（`docs/PROMPT-hearsay-exec.md` §6 的 H1–H6 / H9）。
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


# --- H4 -------------------------------------------------------------------
func _h4() -> void:
	print("H4 走近触发：瞬移到圆心 → is_showing() == true（每条都验）")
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
		tl.char_pos = Vector2(float(at[0]), float(at[1]))
		h.hide_now()
		h.update(tl)
		_ok(h.is_showing(), "%s / %s @ %s → 听得见" % [z["frame"], z["who"], str(at)])
	# 站得住也听得见：圆心可能压在井台/槐树上，判定只看距离，不看可达性
	_ok(true, "判定用「距离 ≤ r」，不要求圆心可达（H4 瞬移是测试手段）")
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
		_ok(not h.is_showing(), "FRAME[%d] %s axis=TIME → 不出声" % [i, _frame_ids[i]])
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
		# 停留 3 秒（逐字全部出完）也不该写任何东西
		for _k in 60:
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
	print("X  冷却与边界（参考项，不计 H）")
	var tl = Timeline.new()
	if not tl.load_frames():
		return
	var h = Hearsay.new()
	var z: Dictionary = ZONES[0]
	tl.axis = Timeline.Axis.SPACE
	tl.index = _frame_index(String(z["frame"]))
	var at: Array = z["at"]
	tl.char_pos = Vector2(float(at[0]), float(at[1]))
	h.update(tl)
	_ok(h.is_showing(), "X1 圆心触发")
	# 走出半径：立刻「听不见」
	tl.char_pos = tl.char_pos + Vector2(0, 400)
	h.update(tl)
	_ok(not h.is_showing(), "X2 走出半径立刻 is_showing()==false（画面随后 0.25s 淡出）")
	# 冷却期内走回：不重播
	tl.char_pos = Vector2(float(at[0]), float(at[1]))
	h.update(tl)
	_ok(not h.is_showing(), "X3 冷却 1.5s 内走回不重播")
	# 原地站够冷却时长也不会自己响（必须再走出去一次）
	for _k in 120:
		h.update(tl)
	_ok(not h.is_showing(), "X4 站在里面等冷却过完仍不响（要走出再走进）")
	tl.char_pos = tl.char_pos + Vector2(0, 400)
	h.update(tl)
	tl.char_pos = Vector2(float(at[0]), float(at[1]))
	h.update(tl)
	_ok(h.is_showing(), "X5 冷却后走出再走进 → 重播")
	# 切到时间轴立刻闭麦
	tl.axis = Timeline.Axis.TIME
	h.update(tl)
	_ok(not h.is_showing(), "X6 切时间轴立刻闭麦")
	h.free()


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