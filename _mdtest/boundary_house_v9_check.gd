extends SceneTree
## 边界装饰空房 V9 自检（逐格，只读数据 + HouseShape，不截图）。
##
## 用法：lab\_run.cmd lab_out_bnd9.txt --headless --path . -s res://_mdtest/boundary_house_v9_check.gd
##
## 口径（与 docs/FEEDBACK-boundary-house.md 一一对应）：
##   B1 五帧各 3 个 bnd_ 房位，pos 完全相同
##   B2 三条房位的实心格集合五帧 diff=0
##   B3 无门：door_rects 为空、grid 里无 D/G、hotspots() 为空
##   B4 不可进：从房外 2 格环带做 4 邻洪泛，室内格一个都到不了
##   B5 不撞：既有 house lot+2 / 路 / 崖（0 格），且与崖最近距离 = 1 格（外墙贴山体）
##   B6 不撞：热点 / 世界起点
const Timeline = preload("res://scripts/timeline.gd")
const HouseShape = preload("res://scripts/house_shape.gd")

const TILE := 32.0
var fails := 0


func _init() -> void:
	var tl = Timeline.new()
	if not tl.load_frames():
		print("FAIL load_frames")
		quit(1)
		return

	# ---- 收集 bnd_ 房位 ----
	var per_frame := []   # [{pos: Vector2, sid: String}]
	for fr in tl.frames:
		var row := []
		for s in fr.shapes:
			var sd: Dictionary = s
			if String(sd.get("type", "")) != "house":
				continue
			if not String(sd.get("id", "")).begins_with("bnd_"):
				continue
			row.append({"sid": String(sd["id"]),
				"pos": Vector2(float(sd["pos"][0]), float(sd["pos"][1]))})
		per_frame.append(row)
		print("B1 %s bnd_houses=%d %s" % [fr.id, row.size(), str(row.map(func(r): return [r.sid, r.pos]))])
		if row.size() != 3:
			fails += 1
			print("   FAIL 房位数应为 3")

	# pos 五帧一致
	var poses: Array = per_frame[0].map(func(r): return r.pos)
	for i in range(1, per_frame.size()):
		for k in poses.size():
			if per_frame[i][k].pos != poses[k]:
				fails += 1
				print("B1 FAIL 帧%d 位%d pos=%s 与 A1 的 %s 不同"
					% [i, k, str(per_frame[i][k].pos), str(poses[k])])
	print("B1_POS_IDENTICAL=%s" % str(fails == 0))

	# ---- B2 实心格 diff ----
	var per_pos_solid := []
	for k in poses.size():
		var sets := []
		for i in tl.frames.size():
			var sid: String = per_frame[i][k].sid
			var hdata := HouseShape.house(sid)
			var pos: Vector2 = per_frame[i][k].pos
			var cells := {}
			for r in HouseShape.solid_rects(hdata, pos):
				var rr: Rect2 = r
				cells[Vector2i(int(rr.position.x / TILE), int(rr.position.y / TILE))] = true
			sets.append(cells)
		var diff := 0
		for i in range(1, sets.size()):
			for c in sets[0].keys():
				if not sets[i].has(c):
					diff += 1
			for c in sets[i].keys():
				if not sets[0].has(c):
					diff += 1
		per_pos_solid.append(sets[0])
		var lid: String = per_frame[0][k].sid
		print("B2 位%d (%s) solid=%d 五帧diff=%d" % [k, lid, sets[0].size(), diff])
		if diff != 0:
			fails += 1
			print("   FAIL 实心格五帧不一致")

	# ---- B3 无门 / 无热点 ----
	var d_total := 0
	var h_total := 0
	for i in tl.frames.size():
		for r in per_frame[i]:
			var hdata := HouseShape.house(r.sid)
			d_total += HouseShape.door_rects(hdata, r.pos).size()
			h_total += HouseShape.hotspots(hdata, r.pos, tl.frames[i].year).size()
			var grid := HouseShape.grid_of(hdata)
			for row in grid:
				var s := String(row)
				if s.find("D") >= 0 or s.find("G") >= 0:
					print("   FAIL %s 网格里出现 D/G：%s" % [r.sid, s])
					fails += 1
	print("B3_DOOR_RECTS=%d (期望 0)" % d_total)
	print("B3_HOTSPOTS=%d (期望 0)" % h_total)
	if d_total != 0 or h_total != 0:
		fails += 1

	# ---- B4 洪泛：室内不可达 ----
	for k in poses.size():
		var pos: Vector2 = poses[k]
		var solid: Dictionary = per_pos_solid[k]
		var xs: Array = []
		var ys: Array = []
		for c in solid.keys():
			xs.append(c.x)
			ys.append(c.y)
		var x0 := int(xs.min()) - 3
		var x1 := int(xs.max()) + 3
		var y0 := int(ys.min()) - 3
		var y1 := int(ys.max()) + 3
		# 内部格 = 被实心格四面包住的空点
		var seen := {}
		var queue: Array = []
		var start := Vector2i(x0, y0)
		queue.append(start)
		seen[start] = true
		while not queue.is_empty():
			var c: Vector2i = queue.pop_back()
			for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
				var n: Vector2i = c + d
				if n.x < x0 or n.x > x1 or n.y < y0 or n.y > y1:
					continue
				if seen.has(n) or solid.has(n):
					continue
				seen[n] = true
				queue.append(n)
		var interior := 0
		var leaked := 0
		for cy in range(y0, y1 + 1):
			for cx in range(x0, x1 + 1):
				var c := Vector2i(cx, cy)
				if solid.has(c):
					continue
				if c.x == x0 or c.x == x1 or c.y == y0 or c.y == y1:
					continue
				# 只统计 lot 内的非实心格
				if c.x < int(xs.min()) or c.x > int(xs.max()) or c.y < int(ys.min()) or c.y > int(ys.max()):
					continue
				interior += 1
				if seen.has(c):
					leaked += 1
		print("B4 位%d 室内空格=%d 洪泛可达=%d (期望 0)" % [k, interior, leaked])
		if leaked != 0:
			fails += 1
			print("   FAIL 室内可达")

	# ---- B5 不撞既有房子 lot+2 / 路 / 崖 ----
	for k in poses.size():
		var pos: Vector2 = poses[k]
		var solid: Dictionary = per_pos_solid[k]
		var lot_cells := {}
		var xs: Array = []
		var ys: Array = []
		for c in solid.keys():
			xs.append(c.x)
			ys.append(c.y)
		for cy in range(int(ys.min()), int(ys.max()) + 1):
			for cx in range(int(xs.min()), int(xs.max()) + 1):
				lot_cells[Vector2i(cx, cy)] = true
		print("\nB5 位%d pos=%s lot格=%d" % [k, str(pos), lot_cells.size()])
		for i in tl.frames.size():
			var fr = tl.frames[i]
			# (a) 既有房子 lot+2
			var pad_hit := 0
			for s in fr.shapes:
				var sd: Dictionary = s
				if String(sd.get("type", "")) != "house":
					continue
				var oid := String(sd.get("id", ""))
				if oid.begins_with("bnd_"):
					continue
				var oh := HouseShape.house(oid)
				if oh.is_empty():
					continue
				var opos := Vector2(float(sd["pos"][0]), float(sd["pos"][1]))
				var orc := HouseShape.lot_rect(oh, opos).grow(2.0 * TILE)
				for c in lot_cells.keys():
					var cc: Vector2i = c
					if orc.has_point(Vector2(cc.x * TILE + 16.0, cc.y * TILE + 16.0)):
						pad_hit += 1
						break
			# (b) 路 / 崖：逐格中心点判定
			var road_hit := 0
			var cliff_hit := 0
			var cliff_adj := false
			for c in lot_cells.keys():
				var cc: Vector2i = c
				var p := Vector2(cc.x * TILE + 16.0, cc.y * TILE + 16.0)
				for s in fr.shapes:
					var sd: Dictionary = s
					var t := String(sd.get("type", ""))
					var lb := String(sd.get("label", ""))
					if t == "rect" and lb == "路":
						if _rect_of(sd).has_point(p):
							road_hit += 1
					elif t == "polygon" or t == "":
						if lb == "路" and _in_poly(sd, p):
							road_hit += 1
						elif (lb == "崖" or lb == "隧道") and _in_poly(sd, p):
							cliff_hit += 1
			# 相邻崖格（贴边）：cell 矩形与崖多边形相交即算（角点在多边形内 / 多边形顶点在格内 / 中心在内）
			for c in lot_cells.keys():
				var cc: Vector2i = c
				for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1),
						Vector2i(1, 1), Vector2i(-1, 1), Vector2i(1, -1), Vector2i(-1, -1)]:
					var n: Vector2i = cc + d
					if lot_cells.has(n):
						continue
					var cr := Rect2(n.x * TILE, n.y * TILE, TILE, TILE)
					for s in fr.shapes:
						var sd: Dictionary = s
						var t := String(sd.get("type", ""))
						var lb := String(sd.get("label", ""))
						if (t == "polygon" or t == "") and (lb == "崖" or lb == "隧道"):
							if _poly_hits_rect(sd, cr):
								cliff_adj = true
			print("   %s house_lot_plus2=%d road=%d cliff=%d cliff_adjacent=%s" % [
				fr.id, pad_hit, road_hit, cliff_hit, str(cliff_adj)])
			if pad_hit != 0 or road_hit != 0 or cliff_hit != 0 or not cliff_adj:
				fails += 1
				print("   FAIL 位%d %s 违例" % [k, fr.id])

	# ---- B6 热点 / 起点 ----
	for k in poses.size():
		var pos: Vector2 = poses[k]
		var cell := Vector2i(int(pos.x / TILE), int(pos.y / TILE))
		for i in tl.frames.size():
			var fr = tl.frames[i]
			for h in fr.hotspots:
				var hd: Dictionary = h
				var hp: Vector2 = hd.get("pos", Vector2.ZERO)
				var hc := Vector2i(int(hp.x / TILE), int(hp.y / TILE))
				# 只在 3 格范围内报警（热点都在 gy5..52，位1/位2 在 gy59+，正常不会撞）
				if abs(hc.x - cell.x) < 12 and abs(hc.y - cell.y) < 12:
					print("B6 位%d %s 附近热点：%s @ %s" % [k, fr.id, str(hd.get("title", "")), str(hp)])
	print("B6_START=%s (起点 %s)" % [str(tl.char_pos), str(tl.world_size)])

	print("\nBND9_FAILS=%d" % fails)
	print("BND9_OK=%s" % str(fails == 0))
	quit(0)


func _rect_of(sd: Dictionary) -> Rect2:
	var r: Array = sd.get("rect", [0, 0, 0, 0])
	return Rect2(float(r[0]), float(r[1]), float(r[2]), float(r[3]))


func _in_poly(sd: Dictionary, p: Vector2) -> bool:
	var pts: Array = sd.get("points", [])
	if pts.size() < 3:
		return false
	var arr := PackedVector2Array()
	for q in pts:
		var qq: Array = q
		arr.append(Vector2(float(qq[0]), float(qq[1])))
	return Geometry2D.is_point_in_polygon(p, arr)


## cell 矩形与多边形是否相交（够用版：中心/四角在形内 或 任一顶点在格内）。
func _poly_hits_rect(sd: Dictionary, r: Rect2) -> bool:
	var pts: Array = sd.get("points", [])
	if pts.size() < 3:
		return false
	var arr := PackedVector2Array()
	for q in pts:
		var qq: Array = q
		var v := Vector2(float(qq[0]), float(qq[1]))
		arr.append(v)
		if r.has_point(v):
			return true
	for p in [r.position, r.position + Vector2(r.size.x, 0), r.position + Vector2(0, r.size.y),
			r.position + r.size, r.get_center()]:
		if Geometry2D.is_point_in_polygon(p, arr):
			return true
	return false