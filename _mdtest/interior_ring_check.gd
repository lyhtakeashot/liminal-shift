extends SceneTree

## 室内触发环门禁（2026-11-30，任务 B：修「站在房屋外侧四角、没进屋却触发室内镜头」）。
##
## 旧判据是 `Rect2(wings).has_point(player_pos)`。wings 矩形的四个角格按
## house_shape.gd:grid_of() 既不是墙也不是室内（'#' 只认「四邻有室内格」的格子，
## 墙角格只有**对角**邻居在室内）⇒ 那 4 格是空地，站在房子外侧的角上照样算「在屋里」。
## 新判据：玩家所在**格**必须是这栋房的室内格 / 门洞格 / 院门格（grid_of 的
## '.' / 'D' / 'G'），或者是被墙围死、从地皮外沿走不进来的空地（四合院天井）。
## 探针 lab/_interior_ring_probe.gd（改前 93/97 个矩形内空地误判为室内，改后 0/97）。
##
## 断言（5 帧 × 数据里 22 栋房；五帧实际摆出来的是 19 栋，empty_e1/e2/e3 全库没被摆过）：
##   A_CORNER_OUT_OUTSIDE 每栋 wings 包围盒的四个角，每角 2 个**外侧**点（共 8 个）→ false；
##   B_WING_CORNER_OUTSIDE 每个 wings 矩形的四个角格（本次 bug 的站位）→ false；
##   C_GAP_CELLS_OUTSIDE   wings 矩形内分类为 ' ' 的格子（角格 + 矩形内空腔）→ false，
##                        例外只有「被墙围死」的天井；
##   D_COURTYARD_OUTSIDE  四合院（shen_a4 / shen_a5）天井中心 → ""（2026-12-01 起天井算户外：
##   E_ROOM_INSIDE         每栋随便取一个 '.' 室内格 → true，且归这一栋；
##   F_FRAMES / G_HOUSES   帧数 5、数据 22 栋、五帧共摆出 19 栋（不摆的 3 栋要点名）；
##   H_ROOFLESS_OUT        残屋 lu_a3（roofless）⇒ 占地内也不进室内视图。
##
## 本门禁不取像素，headless 即可：
##   cmd /c "lab\_run.cmd lab_x.txt -s res://_mdtest/interior_ring_check.gd"

const HouseShape = preload("res://scripts/house_shape.gd")
const TILE := 32.0

## 四合院天井中心格（shen_a4 / shen_a5 同几何：院子 x13..19 / y15..21）。
const COURTYARD_CELL := Vector2i(16, 18)
const COURTYARD_HOUSES := ["shen_a4", "shen_a5"]

var fails := 0
var checks := 0


func _initialize() -> void:
	await process_frame
	var scene: PackedScene = load("res://scenes/main.tscn")
	var inst := scene.instantiate()
	root.add_child(inst)
	for i in 6:
		await process_frame

	var tl = inst.get("tl")
	var world: Control = inst.get_node_or_null("CameraRig/WorldView")
	if tl == null or world == null:
		print("SCENE_BROKEN tl=%s world=%s" % [str(tl), str(world)])
		print("INTERIOR_RING_DONE fails=99 checks=0")
		quit(0)
		return

	var bad_a: Array = []
	var bad_b: Array = []
	var bad_c: Array = []
	var bad_d: Array = []
	var bad_e: Array = []
	var bad_h: Array = []
	var n_a := 0
	var n_b := 0
	var n_b_in := 0
	var n_b_out := 0
	var n_c := 0
	var n_e := 0
	var seen := {}
	var placed := 0
	var nframes: int = (tl.frames as Array).size()

	for fi in nframes:
		tl.index = fi
		inst.call("_refresh_all")
		var f = tl.current()
		for s in f.shapes:
			var sd: Dictionary = s
			if String(sd.get("type", "")) != "house":
				continue
			var sid := String(sd.get("id", ""))
			seen[sid] = true
			placed += 1
			var sp: Array = sd.get("pos", [0, 0])
			var hpos := Vector2(float(sp[0]), float(sp[1]))
			var data: Dictionary = HouseShape.house(sid)
			if data.is_empty():
				bad_a.append("%s MISSING_DATA" % sid)
				continue
			var lot: Array = data.get("lot", [0, 0, 0, 0])
			var lx0 := int(lot[0])
			var ly0 := int(lot[1])
			var grid: Array = HouseShape.grid_of(data)
			var wings: Array = data.get("wings", [])
			var roofless := HouseShape.is_roofless(data)

			# ── A: 包围盒四角外侧 8 点 ──────────────────────────────
			var bb := _wings_bbox(wings)
			var pts_a := _corner_outside_points(bb, hpos)
			var a_true := 0
			for p in pts_a:
				n_a += 1
				if _triggered(world, p) != "":
					a_true += 1
					bad_a.append("%s@%s<%s>" % [sid, str(p), _triggered(world, p)])

			# ── B: 每个 wings 矩形的四个角格 ────────────────────────
			var b_true := 0
			var b_in := 0
			var b_in_ok := 0
			var b_out := 0
			var corner_cells: Array = []
			for w in wings:
				var ww: Array = w
				var wx := int(ww[0])
				var wy := int(ww[1])
				var wwid := int(ww[2])
				var whei := int(ww[3])
				for c in [Vector2i(wx, wy), Vector2i(wx + wwid - 1, wy),
						Vector2i(wx, wy + whei - 1), Vector2i(wx + wwid - 1, wy + whei - 1)]:
					if not corner_cells.has(c):
						corner_cells.append(c)
			for c in corner_cells:
				n_b += 1
				var chb := _ch_at(grid, lx0, ly0, c.x, c.y)
				var who_b := _triggered(world, _cell_center(hpos, c))
				# 角格按 grid_of 分类分两种：' ' 空地 = 房子外侧（必须 false，本次 bug）；
				# '.'/'D'/'G' = 这栋房真正的室内（必须 true，shen_a4 的天井翼就是这样）。
				if chb == "." or chb == "D" or chb == "G":
					n_b_in += 1
					b_in += 1
					if who_b != sid:
						bad_b.append("%s@%s<in ch=%s who=%s>" % [sid, str(c), chb, who_b])
					else:
						b_in_ok += 1
				else:
					n_b_out += 1
					b_out += 1
					if who_b != "":
						b_true += 1
						if roofless:
							bad_h.append("%s@%s<%s>" % [sid, str(c), who_b])
						else:
							bad_b.append("%s@%s<out ch=%s who=%s>" % [sid, str(c), chb, who_b])

			# ── C: wings 矩形内的 ' ' 格子（天井除外）───────────────
			var enclosed := _enclosed_empty_cells(grid, lot)
			var c_true := 0
			var gap_cells: Array = []
			for w in wings:
				var w2: Array = w
				var x0 := int(w2[0])
				var y0 := int(w2[1])
				var x1 := x0 + int(w2[2])
				var y1 := y0 + int(w2[3])
				for j in range(y0, y1):
					for i in range(x0, x1):
						if _ch_at(grid, lx0, ly0, i, j) != " ":
							continue
						var cell := Vector2i(i, j)
						if gap_cells.has(cell):
							continue
						gap_cells.append(cell)
						n_c += 1
						var who_c := _triggered(world, _cell_center(hpos, cell))
						if who_c == "":
							continue
						c_true += 1
						var is_court := enclosed.has(cell) and not roofless
						if not is_court:
							bad_c.append("%s@%s<%s>" % [sid, str(cell), who_c])

			# ── D: 四合院天井中心（2026-12-01 起天井 = 户外 ⇒ 不进屋）──────
			if COURTYARD_HOUSES.has(sid):
				var cp := _cell_center(hpos, COURTYARD_CELL)
				var who_d := _triggered(world, cp)
				if who_d != "":
					bad_d.append("%s@%s<%s>" % [sid, str(COURTYARD_CELL), who_d])

			# ── E: 一个室内格 '.' 的格心 ───────────────────────────
			var room: Variant = _first_char_cell(grid, lot, ".")
			var e_ok := "n/a"
			if room != null:
				n_e += 1
				var who_e := _triggered(world, _cell_center(hpos, room))
				e_ok = "true" if who_e == sid else "false"
				if roofless:
					# 残屋没有室内视图：命中反而是 bug（归到 H）
					if who_e != "":
						bad_h.append("%s@%s<%s>" % [sid, str(room), who_e])
				elif who_e != sid:
					bad_e.append("%s@%s<%s>" % [sid, str(room), who_e])

			print("HOUSE frame=%s id=%-10s pos=%s wings=%d roofless=%s | A=%d/8 true | B_out=%d/%d true | B_in=%d/%d ok | C=%d/%d true | room=%s" % [
				String(f.id), sid, str(hpos), wings.size(), str(roofless),
				a_true, b_true, b_out, b_in_ok, b_in, c_true, gap_cells.size(), e_ok])

	# ── 汇总 ───────────────────────────────────────────────────
	_ck("A_CORNER_OUT_OUTSIDE", bad_a.is_empty(), "%d/%d points false%s" % [
		n_a, n_a, _tail(bad_a)])
	_ck("B_WING_CORNER_CELLS", bad_b.is_empty(),
		"%d corner cells (out=%d must be false / in=%d must be true)%s" % [
		n_b, n_b_out, n_b_in, _tail(bad_b)])
	_ck("C_GAP_CELLS_OUTSIDE", bad_c.is_empty(), "%d/%d gap cells%s" % [
		n_c, n_c, _tail(bad_c)])
	_ck("D_COURTYARD_OUTSIDE", bad_d.is_empty(), "courtyard center -> outdoor%s" % _tail(bad_d))
	_ck("E_ROOM_INSIDE", bad_e.is_empty(), "%d room cells -> own house%s" % [n_e, _tail(bad_e)])
	_ck("H_ROOFLESS_OUT", bad_h.is_empty(), "lu_a3(roofless) never triggers%s" % _tail(bad_h))
	_ck("F_FRAMES", nframes == 5, "frames=%d" % nframes)
	var all_ids: Array = HouseShape.load_all().keys()
	var unplaced: Array = []
	for hid in all_ids:
		if not seen.has(String(hid)):
			unplaced.append(String(hid))
	_ck("G_HOUSES", all_ids.size() == 22 and placed == 20 and seen.size() == 19
			and unplaced.size() == 3,
		"data=%d placed_instances=%d distinct=%d unplaced=%s" % [
			all_ids.size(), placed, seen.size(), ",".join(unplaced)])

	print("INTERIOR_RING_DONE fails=%d checks=%d" % [fails, checks])
	quit(0)


## 打点：把玩家放到 p，现算室内状态，返回触发的那栋 id（"" = 没触发）。
func _triggered(world: Control, p: Vector2) -> String:
	world.set_player_pos(p)
	world.call("refresh_interior")
	return String(world.get("interior_house"))


func _cell_center(hpos: Vector2, c: Vector2i) -> Vector2:
	return hpos + (Vector2(c) + Vector2(0.5, 0.5)) * TILE


## wings 相对格坐标的包围盒 [x0, y0, w, h]。
func _wings_bbox(wings: Array) -> Array:
	var x0 := 1 << 30
	var y0 := 1 << 30
	var x1 := -(1 << 30)
	var y1 := -(1 << 30)
	for w in wings:
		var ww: Array = w
		x0 = mini(x0, int(ww[0]))
		y0 = mini(y0, int(ww[1]))
		x1 = maxi(x1, int(ww[0]) + int(ww[2]))
		y1 = maxi(y1, int(ww[1]) + int(ww[3]))
	return [x0, y0, x1 - x0, y1 - y0]


## 包围盒四角各 2 个外侧点：① 对角外 1 格格心；② 沿长边方向再出 1 格格心。
## 8 个点全部落在包围盒之外（不碰任何 wings 矩形）。
func _corner_outside_points(bb: Array, hpos: Vector2) -> Array:
	var x0 := int(bb[0])
	var y0 := int(bb[1])
	var x1 := int(bb[0]) + int(bb[2])
	var y1 := int(bb[1]) + int(bb[3])
	var pairs := [
		[Vector2i(x0 - 1, y0 - 1), Vector2i(x0 - 2, y0 - 1)],
		[Vector2i(x1, y0 - 1), Vector2i(x1 + 1, y0 - 1)],
		[Vector2i(x0 - 1, y1), Vector2i(x0 - 2, y1)],
		[Vector2i(x1, y1), Vector2i(x1 + 1, y1)],
	]
	var pts: Array = []
	for pair in pairs:
		for c in pair:
			pts.append(_cell_center(hpos, c))
	return pts


## 被墙围死、从地皮外沿走不进来的空地（天井）。判据只有一条：走得到 = 院子（室外）。
## 地皮边界不是墙 ⇒ 贴边的空地一律「走得到」（房子外侧的墙角格就靠这一条判成室外）。
func _enclosed_empty_cells(grid: Array, lot: Array) -> Dictionary:
	var lx0 := int(lot[0])
	var ly0 := int(lot[1])
	var h := grid.size()
	var w := 0
	for row in grid:
		w = maxi(w, String(row).length())
	var seen := {}
	var queue: Array = []
	for j in h:
		for i in w:
			if (i == 0 or j == 0 or i == w - 1 or j == h - 1) and _ch_of(grid, i, j) != "#":
				var c0 := Vector2i(i, j)
				if not seen.has(c0):
					seen[c0] = true
					queue.append(c0)
	while not queue.is_empty():
		var c: Vector2i = queue.pop_back()
		for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			var n: Vector2i = c + d
			if n.x < 0 or n.y < 0 or n.x >= w or n.y >= h:
				continue
			if seen.has(n) or _ch_of(grid, n.x, n.y) == "#":
				continue
			seen[n] = true
			queue.append(n)
	var out := {}
	for j in h:
		for i in w:
			if _ch_of(grid, i, j) != " ":
				continue
			var cell := Vector2i(lx0 + i, ly0 + j)
			if seen.has(Vector2i(i, j)):
				continue
			out[cell] = true
	return out


func _first_char_cell(grid: Array, lot: Array, ch: String) -> Variant:
	var lx0 := int(lot[0])
	var ly0 := int(lot[1])
	for j in grid.size():
		var line := String(grid[j])
		for i in line.length():
			if line[i] == ch:
				return Vector2i(lx0 + i, ly0 + j)
	return null


func _ch_of(grid: Array, i: int, j: int) -> String:
	if j < 0 or j >= grid.size():
		return "?"
	var line := String(grid[j])
	if i < 0 or i >= line.length():
		return "?"
	return line[i]


func _ch_at(grid: Array, lx0: int, ly0: int, i: int, j: int) -> String:
	return _ch_of(grid, i - lx0, j - ly0)


func _tail(arr: Array) -> String:
	if arr.is_empty():
		return ""
	var shown: Array = []
	for i in mini(arr.size(), 6):
		shown.append(String(arr[i]))
	var s := "  first: " + ", ".join(shown)
	if arr.size() > 6:
		s += " (+%d)" % (arr.size() - 6)
	return s


func _ck(name: String, ok: bool, detail: String) -> void:
	checks += 1
	if not ok:
		fails += 1
	print("%s %s  %s" % ["PASS" if ok else "FAIL", name, detail])