extends SceneTree

## 定位探针（2026-11-29 door-fix）：两栋「进不去」的房子到底被什么挡住。
## 用户实测原话：
##   ① a3 陆家「墙都已经消失了不少，但还是没法进去，这里的墙的实体没处理好」
##   ② a3 磨坊账房「门应该被挡住了」
##
## 做法：**不猜**，沿门轴每 4px 采一点，逐点问三件事：
##   · is_free()        —— 墙层（HouseShape.solid_rects + 河/坝等手写形状）
##   · furniture_free() —— 家具层（timeline.gd，矩形内收 FURN_INSET=4）
##   · 门矩形命中       —— HouseShape.door_rects 里有没有这一格
## 挡路时继续往下一层问「第一个撞上的 shape id + rect」，所以输出里能直接看到
## 「是谁挡的、挡在哪一格」。另外把门洞的实际可站带宽也量出来（32px 门洞 vs 28px 人身）。
##
## 跑法：cmd /c "lab\_run.cmd lab\_door_probe.txt --path . -s res://lab/_door_probe.gd"

const Timeline = preload("res://scripts/timeline.gd")
const FrameData = preload("res://scripts/frame_data.gd")
const HouseShape = preload("res://scripts/house_shape.gd")

const TILE := 32.0
var R := FrameData.CHAR_RADIUS   # 2026-11-29：身体 28×28 → 22×22，直读常量别再写死

var tl


func _init() -> void:
	tl = Timeline.new()
	if not tl.load_frames():
		print("PROBE_FAIL load_frames")
		quit(1)
		return

	print("=== DOOR PROBE ===")
	print("frames=%d world=%.0fx%.0f" % [tl.frames.size(), tl.world_size.x, tl.world_size.y])

	# 0. 每帧固体规模 + 全帧门格清点（给 node 复刻脚本对表用）
	for fi in tl.frames.size():
		var doors := 0
		for d in _all_doors(tl.frames[fi]):
			doors += 1
		print("FRAME[%d] %-9s solids=%d doorgrid=%d" % [
			fi, tl.frames[fi].id, tl.frames[fi].solid_rects.size(), doors])

	# 1. 两栋房子的网格（残垣 = demolished 只影响渲染高度，这里全是 '#'）
	_dump_grid("lu_a3")
	_dump_grid("mill_a3")

	# 2. 门轴逐点采样
	var fi := _fi("a3_1976")
	tl.index = fi
	tl.phasing = false
	_scan_doors("lu_a3")
	_scan_doors("mill_a3")

	# 3. 连通性：从院门外 2 格 BFS 能走到哪些格子（格心、含家具）
	for hid in ["lu_a3", "mill_a3"]:
		_reach_report(hid, fi)

	# 4. 门洞可站带宽度（证明「32px 门洞只剩 4px」）
	for hid in ["lu_a3", "mill_a3"]:
		_band_width(hid, fi)

	print("PROBE_DONE")
	quit(0)


func _fi(id: String) -> int:
	for i in tl.frames.size():
		if tl.frames[i].id == id:
			return i
	return -1


func _house_pos(hid: String) -> Vector2:
	for s in tl.frames[tl.index].shapes:
		var sd: Dictionary = s
		if String(sd.get("type", "")) == "house" and String(sd.get("id", "")) == hid:
			var sp: Array = sd.get("pos", [0, 0])
			return Vector2(float(sp[0]), float(sp[1]))
	return Vector2.INF


## 复刻 HouseShape.grid_of 的行（不 import 内部函数：它已经在 house_shape.gd 里做同一件事，
## 这里只是把字符网格打印出来给人看）。
## 墙走向：南北墙（上下两个邻居都是墙）⇒ 门轴沿 x（人往东西走）。
## 注意别写成判左右邻居——那样认出的是「东西走向的墙」，方向刚好反。
## 门洞通行轴：上下都是墙 ⇒ 南北墙（人走东西）；左右都是墙 ⇒ 东西墙（人走南北）；
## 上下都空（两格宽院门的一格）⇒ 当东西墙；其余兜底按南北墙。
func _vertical_wall(grid: Array, i: int, j: int) -> bool:
	var up := _wch(grid, i, j - 1)
	var dn := _wch(grid, i, j + 1)
	var lf := _wch(grid, i - 1, j)
	var rt := _wch(grid, i + 1, j)
	if up and dn:
		return true
	if lf and rt:
		return false
	if not up and not dn:
		return false
	return true


func _wch(grid: Array, i: int, j: int) -> bool:
	if j < 0 or j >= grid.size():
		return false
	var row := String(grid[j])
	if i < 0 or i >= row.length():
		return false
	return row[i] == "#"


func _dump_grid(hid: String) -> void:
	var data := HouseShape.house(hid)
	var lot: Array = data.get("lot", [0, 0, 0, 0])
	var grid := HouseShape.grid_of(data)
	print("--- GRID %s lot=%s ---" % [hid, str(lot)])
	for j in grid.size():
		print("  %2d |%s|" % [int(lot[1]) + j, String(grid[j])])


func _all_doors(frame) -> Array:
	var out: Array = []
	for s in frame.shapes:
		var sd: Dictionary = s
		if String(sd.get("type", "")) != "house":
			continue
		var data := HouseShape.house(String(sd.get("id", "")))
		if data.is_empty():
			continue
		var sp: Array = sd.get("pos", [0, 0])
		var hpos := Vector2(float(sp[0]), float(sp[1]))
		var lot: Array = data.get("lot", [0, 0, 0, 0])
		var grid := HouseShape.grid_of(data)
		for j in grid.size():
			var row := String(grid[j])
			for i in row.length():
				var ch := row[i]
				if ch != "D" and ch != "G":
					continue
				out.append({
					"house": String(sd.get("id", "")), "ch": ch,
					"cell": Vector2i(int(lot[0]) + i, int(lot[1]) + j),
					"pos": hpos + Vector2(float(lot[0] + i) * TILE + TILE * 0.5,
						float(lot[1] + j) * TILE + TILE * 0.5),
				})
	return out


## 挡住 at 的第一个 shape（按 FrameData.setup 的同一条展开路径逐 shape 复算）
func _blocker(frame, at: Vector2) -> Dictionary:
	var probe := Rect2(at.x - R, at.y - R, R * 2.0, R * 2.0)
	for s in frame.shapes:
		var sd: Dictionary = s
		var stype := String(sd.get("type", ""))
		var rects: Array = []
		var sid := String(sd.get("id", ""))
		if stype == "house":
			var sp: Array = sd.get("pos", [0, 0])
			var hdata := HouseShape.house(sid)
			if hdata.is_empty() or not bool(sd.get("solid", false)):
				continue
			rects = HouseShape.solid_rects(hdata, Vector2(float(sp[0]), float(sp[1])))
		if rects.is_empty():
			continue
		for r in rects:
			if (r as Rect2).intersects(probe):
				return {"id": sid, "type": stype, "rect": r}
	# 房子之外的手写形状：从 frame.solid_rects 里找（没法回id，给 rect 就够）
	for r in frame.solid_rects:
		if (r as Rect2).intersects(probe) and not _in_any_house_rects(frame, r):
			return {"id": "手写形状(rect/circle/polygon 切片)", "type": "shape", "rect": r}
	return {}


func _in_any_house_rects(frame, r: Rect2) -> bool:
	for s in frame.shapes:
		var sd: Dictionary = s
		if String(sd.get("type", "")) != "house":
			continue
		var sp: Array = sd.get("pos", [0, 0])
		var hdata := HouseShape.house(String(sd.get("id", "")))
		if hdata.is_empty():
			continue
		for hr in HouseShape.solid_rects(hdata, Vector2(float(sp[0]), float(sp[1]))):
			if (hr as Rect2) == r:
				return true
	return false


func _door_rect_hit(frame, at: Vector2) -> String:
	for s in frame.shapes:
		var sd: Dictionary = s
		if String(sd.get("type", "")) != "house":
			continue
		var sp: Array = sd.get("pos", [0, 0])
		var hdata := HouseShape.house(String(sd.get("id", "")))
		if hdata.is_empty():
			continue
		for d in HouseShape.door_rects(hdata, Vector2(float(sp[0]), float(sp[1]))):
			var dd: Dictionary = d
			if (dd["rect"] as Rect2).has_point(at):
				return "%s %s" % [String(sd.get("id", "")), "G" if bool(dd.get("gate", false)) else "D"]
	return "-"


func _scan_doors(hid: String) -> void:
	tl.index = _fi("a3_1976")
	var frame = tl.current()
	var hpos := _house_pos(hid)
	var data := HouseShape.house(hid)
	var lot: Array = data.get("lot", [0, 0, 0, 0])
	var grid := HouseShape.grid_of(data)
	print("")
	print("=== 门轴采样 %s pos=%s ===" % [hid, str(hpos)])
	for j in grid.size():
		var row := String(grid[j])
		for i in row.length():
			var ch := row[i]
			if ch != "D" and ch != "G":
				continue
			var cell := Vector2i(int(lot[0]) + i, int(lot[1]) + j)
			var c := hpos + Vector2(float(cell.x) * TILE + TILE * 0.5,
				float(cell.y) * TILE + TILE * 0.5)
			var vert := _vertical_wall(grid, i, j)   # 南北墙 ⇒ 人往东西走
			print("-- 门 %s(%d,%d) 格心=%s 墙走向=%s" % [
				ch, cell.x, cell.y, str(c), "南北(人走东西)" if vert else "东西(人走南北)"])
			var axis := Vector2.RIGHT if vert else Vector2.DOWN
			# 从门外 2 格(-64) 到屋内 6 格(+192)，每 4px
			var first_block := {}
			var free_n := 0
			var samples := 0
			for k in range(-64, 193, 4):
				var at: Vector2 = c + axis * float(k)
				samples += 1
				var raw_ok: bool = frame.is_free(at)
				tl.index = _fi("a3_1976")
				var fu_ok: bool = tl.furniture_free(at)
				var f_ok: bool = tl.is_walkable(at)   # 实际生效判定（2026-11-29 起无任何豁免）
				var door_hit := _door_rect_hit(frame, at)
				if f_ok:
					free_n += 1
				var tag := "可走"
				var blk := {}
				# 2026-11-29 语义简化：solid_free() 不再有门洞 / 拆墙豁免分支，
				# 「墙层挡但实际可走」这种情况理论上是 0 —— 保留一层保险打印。
				if not raw_ok and f_ok:
					tag = "墙层挡但 walk 为真（不该出现）"
				elif not raw_ok:
					blk = _blocker(frame, at)
					tag = "墙挡 %s %s" % [str(blk.get("id", "?")), str(blk.get("rect", ""))]
					if first_block.is_empty():
						first_block = {"at": at, "k": k, "by": "墙", "id": blk.get("id", "?"), "rect": blk.get("rect", Rect2())}
				elif not fu_ok:
					var fr := _furn_hit(at)
					tag = "家具挡 %s %s" % [str(fr.get("name", "?")), str(fr.get("rect", ""))]
					if first_block.is_empty():
						first_block = {"at": at, "k": k, "by": "家具", "id": fr.get("name", "?"), "rect": fr.get("rect", Rect2())}
				print("   %+5dpx %-7s wall=%-5s furn=%-5s walk=%-5s door_rect=%-8s %s" % [
					k, "(门内)" if k >= 0 else "(门外)", str(raw_ok), str(fu_ok), str(f_ok), door_hit, tag])
			print("   >>> 采样 %d 点，可走 %d 点（%.0f%%）" % [
				samples, free_n, 100.0 * float(free_n) / float(samples)])
			if first_block.is_empty():
				print("   >>> 第一处挡路：无（门轴全程可走）")
			else:
				print("   >>> 第一处挡路：%s轴 %+dpx 处 by=%s id=%s rect=%s" % [
					"东西" if vert else "南北", int(first_block["k"]),
					String(first_block["by"]), String(first_block["id"]),
					str(first_block["rect"])])


func _furn_hit(at: Vector2) -> Dictionary:
	for layer in tl._furniture_layers(tl.index):
		var ld: Dictionary = layer
		if not (ld["lot"] as Rect2).has_point(at):
			continue
		var probe := Rect2(at.x - R, at.y - R, R * 2.0, R * 2.0)
		for rect in ld["rects"]:
			if (rect as Rect2).grow(-Timeline.FURN_INSET).intersects(probe):
				return {"name": String(ld["id"]), "rect": rect}
	return {}


## 门洞垂直于人流方向的可站带宽：在门格中心那条线上垂直扫 ±40px（每 1px），
## 找「穿过中心点」的那段连续可走区间宽度 —— 这就是玩家实际能踩的容错宽度。
func _band_width(hid: String, fi: int) -> void:
	tl.index = fi
	var hpos := _house_pos(hid)
	var data := HouseShape.house(hid)
	var lot: Array = data.get("lot", [0, 0, 0, 0])
	var grid := HouseShape.grid_of(data)
	for j in grid.size():
		var row := String(grid[j])
		for i in row.length():
			var ch := row[i]
			if ch != "D" and ch != "G":
				continue
			var c := hpos + Vector2(float(int(lot[0]) + i) * TILE + TILE * 0.5,
				float(int(lot[1]) + j) * TILE + TILE * 0.5)
			var vert := _vertical_wall(grid, i, j)
			var perp := Vector2.DOWN if vert else Vector2.RIGHT
			var lo := 0
			while lo > -40 and tl.is_walkable(c + perp * float(lo - 1)):
				lo -= 1
			var hi := 0
			while hi < 40 and tl.is_walkable(c + perp * float(hi + 1)):
				hi += 1
			var w := hi - lo + 1
			print("BAND %s %s(%d,%d) 中心=%s 可站带宽=%dpx（人身 %dpx ⇒ 容错 ±%dpx）" % [
				hid, ch, int(lot[0]) + i, int(lot[1]) + j, str(c), w, int(R * 2.0), (w - int(R * 2.0)) / 2])


## 从「院门外 1 格」做格心 BFS（走实际生效判定 tl.is_walkable，含家具/门洞/拆墙），
## 看哪些房间走得到。
func _reach_report(hid: String, fi: int) -> void:
	tl.index = fi
	var data := HouseShape.house(hid)
	var lot: Array = data.get("lot", [0, 0, 0, 0])
	var grid := HouseShape.grid_of(data)
	var hpos := _house_pos(hid)
	# 起点：gate 格再往屋外 1 格（南墙门 → y+1）
	var start := Vector2i(-9999, -9999)
	for j in grid.size():
		var row := String(grid[j])
		for i in row.length():
			if row[i] == "G":
				start = Vector2i(int(lot[0]) + i, int(lot[1]) + j + 1)
	if start.x == -9999:
		print("REACH %s 无院门，跳过" % hid)
		return
	var seen := {}
	var queue: Array = [start]
	var q := 0
	seen[start] = true
	while q < queue.size():
		var cur: Vector2i = queue[q]
		q += 1
		for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			var nb: Vector2i = cur + (d as Vector2i)
			if seen.has(nb):
				continue
			if nb.x < int(lot[0]) or nb.y < int(lot[1]) or nb.x >= int(lot[0]) + int(lot[2]) or nb.y >= int(lot[1]) + int(lot[3]):
				continue
			var p := hpos + Vector2(float(nb.x) * TILE + TILE * 0.5, float(nb.y) * TILE + TILE * 0.5)
			if not tl.is_walkable(p):
				continue
			seen[nb] = true
			queue.append(nb)
	# 每个房间（rooms 字段）是否可达
	var line := []
	for r in data.get("rooms", []):
		var rr: Array = r
		var room_cells := 0
		var room_hit := 0
		for jj in range(int(rr[1]), int(rr[3]) + 1):
			for ii in range(int(rr[0]), int(rr[2]) + 1):
				room_cells += 1
				if seen.has(Vector2i(ii, jj)):
					room_hit += 1
		line.append("%s %d/%d %s" % [String(rr[4]), room_hit, room_cells,
			"可达" if room_hit > 0 else "❌不可达"])
	print("REACH %s 自院门外 %s 起（格心 BFS，含家具）: %s" % [hid, str(start), " | ".join(line)])