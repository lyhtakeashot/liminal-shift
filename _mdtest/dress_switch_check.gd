extends SceneTree

## D3 门禁：跨帧切帧不卡墙（引擎真判定）
##
## 任务书 §4 D3：5 帧 × 5 帧，对每个 (A,B)，取 A 帧所有可站格的中心，
## 切到 B 帧后 is_walkable() 必须仍为 true。
## 判定一律走 Timeline.is_walkable()（= in_world + current().is_free()），
## 不用 Python 复刻 —— 这一条要证明的是「引擎自己认为能站」。
##
## ⚠️ 为什么有两个口径：
##   本项目的房屋是**按年代各自变形**的（磨坊/沈家/周家/超市/小学…），
##   同一格在 A 帧是院子、B 帧是墙，这属于既有设计（时间之门/虚化），
##   不是本次装饰引入的。所以：
##     FULL  = 全图逐格比（含房墙，信息用）
##     NOLOT = 剔除「A 或 B 帧房屋 lot」内的格子后比（**门禁口径**）
##   任务书 §0 的「既有 8 格」正是 NOLOT 口径下的差额。
##
## 既有债白名单（任务书 §0 允许、本次不许增加）：
##   · 路标债（8 格）：a4/a5 独有的 4 根 type=rect 立式「路标」(16×32, y=1732)
##     每根在 28px probe 口径下压住 2 格 ⇒ (a1|a2|a3) → (a4|a5) 各 8 格。
##   · 老井债（4 格）：a1 的「老井」是 solid circle r=32，a2–a5 同一口井改成非实心
##     ⇒ (a2|a3|a4|a5) → a1 各 4 格。
## 除白名单外的任何 NOLOT mismatch = 本次新装饰引入的墙 = 门禁红。
##
## 跑法： godot --headless --path . -s res://_mdtest/dress_switch_check.gd

const Timeline = preload("res://scripts/timeline.gd")

const HOUSES_PATH := "res://_ref/houses/houses_data.json"
const TILE := 32.0
const GW := 150
const GH := 112

## 路标压住的 8 格（世界格坐标）
const SIGN_DEBT := [
	[25, 54], [50, 54], [81, 54], [106, 54],
	[25, 55], [50, 55], [81, 55], [106, 55],
]
## 老井压住的 4 格
const WELL_DEBT := [[63, 25], [64, 25], [63, 26], [64, 26]]

const OLD3 := ["a1_1926", "a2_1951", "a3_1976"]
const NEW2 := ["a4_2001", "a5_2026"]


func _load_houses() -> Dictionary:
	var f := FileAccess.open(HOUSES_PATH, FileAccess.READ)
	if f == null:
		return {}
	var data = JSON.parse_string(f.get_as_text())
	f.close()
	# 顶层就是一个数组（不是 {"houses": [...]}）
	if typeof(data) != TYPE_ARRAY:
		return {}
	var out := {}
	for h in data:
		out[String(h.get("id", ""))] = h
	return out


## 帧的房屋 lot 格集合（lot=[x0,y0,x1,y1] 是**格**且含两端）
func _lot_cells(frame, houses: Dictionary) -> Dictionary:
	var cells := {}
	for sd in frame.shapes:
		if String(sd.get("type", "")) != "house":
			continue
		var hid := String(sd.get("id", ""))
		var h: Dictionary = houses.get(hid, {})
		if h.is_empty():
			continue
		var lot: Array = h.get("lot", [0, 0, 0, 0])
		var pos: Array = sd.get("pos", [0, 0])
		var bx := int(float(pos[0]) / TILE)
		var by := int(float(pos[1]) / TILE)
		for gy in range(by + int(lot[1]), by + int(lot[3]) + 1):
			for gx in range(bx + int(lot[0]), bx + int(lot[2]) + 1):
				cells["%d,%d" % [gx, gy]] = true
	return cells


func _init() -> void:
	var tl = Timeline.new()
	if not tl.load_frames():
		print("FAIL load_frames")
		quit(1)
		return
	var houses := _load_houses()
	print("HOUSES=%d" % houses.size())

	var ids: Array = []
	var lots: Array = []
	for f in tl.frames:
		ids.append(String(f.id))
		lots.append(_lot_cells(f, houses))

	# ---- 逐帧可站表（每帧只算一次，共 5×16800 次引擎判定）----
	var grids: Array = []
	for i in ids.size():
		tl.index = i
		var g: Array = []
		for gy in GH:
			var row: Array = []
			for gx in GW:
				row.append(tl.is_walkable(Vector2(gx * TILE + TILE * 0.5, gy * TILE + TILE * 0.5)))
			g.append(row)
		grids.append(g)
		var standable := 0
		for row in g:
			for v in row:
				if v:
					standable += 1
		print("FRAME %s index=%d standable=%d lot_cells=%d" % [ids[i], i, standable, (lots[i] as Dictionary).size()])

	var sign_set := {}
	for c in SIGN_DEBT:
		sign_set["%d,%d" % [c[0], c[1]]] = true
	var well_set := {}
	for c in WELL_DEBT:
		well_set["%d,%d" % [c[0], c[1]]] = true

	var total_new := 0
	var total_debt := 0
	var total_full := 0
	var worst := 0
	for a in ids.size():
		for b in ids.size():
			if a == b:
				continue
			var ga: Array = grids[a]
			var gb: Array = grids[b]
			var lot_a: Dictionary = lots[a]
			var lot_b: Dictionary = lots[b]
			var debt := 0
			var full := 0
			var fresh: Array = []
			for gy in GH:
				var ra: Array = ga[gy]
				var rb: Array = gb[gy]
				for gx in GW:
					if not ra[gx] or rb[gx]:
						continue
					full += 1
					var key := "%d,%d" % [gx, gy]
					if lot_a.has(key) or lot_b.has(key):
						continue
					var known := false
					if sign_set.has(key) and OLD3.has(ids[a]) and NEW2.has(ids[b]):
						known = true
					elif well_set.has(key) and ids[b] == "a1_1926":
						known = true
					if known:
						debt += 1
					else:
						fresh.append([gx, gy])
			total_debt += debt
			total_new += fresh.size()
			total_full += full
			worst = maxi(worst, fresh.size())
			print("PAIR %s -> %s full=%d nolot_debt=%d nolot_new=%d%s" % [
				ids[a], ids[b], full, debt, fresh.size(),
				"" if fresh.is_empty() else " cells=" + str(fresh.slice(0, 10))])

	print("DRESS_SWITCH_FULL_MISMATCH=%d (含房墙年代差异，仅信息用)" % total_full)
	print("DRESS_SWITCH_DEBT=%d (既有债，待 lead 裁定；期望 64)" % total_debt)
	print("DRESS_SWITCH_NEW_MISMATCH=%d (期望 0，NOLOT 口径)" % total_new)
	print("DRESS_SWITCH_WORST_PAIR=%d" % worst)
	print("DRESS_SWITCH_OK=%s" % (total_new == 0))
	print("DRESS_SWITCH_DONE fails=%d checks=%d" % [total_new, ids.size() * (ids.size() - 1)])
	quit(0 if total_new == 0 else 2)