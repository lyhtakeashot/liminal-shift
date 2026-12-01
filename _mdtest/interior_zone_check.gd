extends SceneTree

## 区域门禁 Z1–Z5（2026-12-01，INTERIOR-ZONE 任务 §4）。
##
## 被测口径：`scripts/world_view.gd` 的
##   `_is_open_room()`      —— 天井/院子/操场（色键 yard/field）+ 名字带「廊」的连廊/凹廊/走廊
##   `_interior_cells_of()` —— 室内视图格集合 = 老 `_inside_cells_of()` − 户外房间区
##   `_player_in_room()`    —— `refresh_interior()` 真正用的判据
## 天井/连廊/凹廊/院子/操场一律算户外：不进屋、不黑幕、不夹相机、不画房顶
## （房顶仍由 `_player_inside()` 判，站进去照样掀顶，见 world_view.gd 注释）。
##
## Z1 室内不误伤：每栋非残屋，有室内格；每个「非户外房间」的中心格都在集合里；
##               地皮外一格的空地不在集合里。
## Z2 户外房间判户外：每栋每个户外房间的中心格都不在集合里；能摆出来的三栋
##                   （shen_a5 / shen_a3 / school）站进去 `interior_house` 必为 ""。
## Z3 操场非实体 + 户外：school 操场 36×10 格无一被 `solid_rects()` 覆盖，中心格判户外。
## Z4 拆墙格不再是缝：shen_a5 的 x14/x22 拆墙格判户外；沿天井横穿实际翻转 0 次；
##                   shen_a3 连廊带横穿实际翻转 0 次。
## Z5 各栋独立不串味：五帧里每栋摆出来的房，每个非户外房间的中心格 →
##                   `interior_house` 都等于它自己。
##
## 跑法：cmd /c "lab\_run.cmd lab\_out_iz.txt -s res://_mdtest/interior_zone_check.gd"

const HouseShape = preload("res://scripts/house_shape.gd")
const TILE := 32.0

var fails := 0
var checks := 0
var inst: Node = null
var tl = null
var world: Control = null


func _initialize() -> void:
	await process_frame
	var scene: PackedScene = load("res://scenes/main.tscn")
	inst = scene.instantiate()
	root.add_child(inst)
	for i in 6:
		await process_frame
	tl = inst.get("tl")
	world = inst.get("world")
	if tl == null or world == null:
		print("SCENE_BROKEN tl=%s world=%s" % [str(tl), str(world)])
		print("interior_zone DONE fails=99 checks=0")
		quit(0)
		return

	_z1()
	_z2()
	_z3()
	_z4()
	_z5()

	print("interior_zone %s  fails=%d checks=%d" % [
		"ALL PASS" if fails == 0 else "HAS FAIL", fails, checks])
	inst.queue_free()
	await process_frame
	quit(0)


# ── Z1 室内不误伤 ─────────────────────────────────────────────
func _z1() -> void:
	var bad: Array = []
	var n := 0
	for hid in _ids():
		var data: Dictionary = HouseShape.house(hid)
		if HouseShape.is_roofless(data):
			continue
		var cells: Dictionary = world.call("_interior_cells_of", data)
		if cells.is_empty():
			bad.append("%s|集合为空" % hid)
			continue
		for room in HouseShape.room_rects(data, Vector2.ZERO):
			if _is_open(room):
				continue
			var c := _room_center(room)
			n += 1
			if not cells.has(c):
				bad.append("%s|%s|%s" % [hid, String(room["name"]), str(c)])
		var lot: Array = data.get("lot", [0, 0, 0, 0])
		var outside := Vector2i(int(lot[0]) - 1, int(lot[1]) - 1)
		if cells.has(outside):
			bad.append("%s|地皮外格混进室内 %s" % [hid, str(outside)])
	_ck("Z1_ROOM_IN", bad.is_empty(), "%d 个房心全在室内集合%s" % [n, _tail(bad)])


# ── Z2 户外房间判户外 ─────────────────────────────────────────
func _z2() -> void:
	var bad: Array = []
	var n := 0
	for hid in _ids():
		var data: Dictionary = HouseShape.house(hid)
		var cells: Dictionary = world.call("_interior_cells_of", data)
		for room in HouseShape.room_rects(data, Vector2.ZERO):
			if not _is_open(room):
				continue
			var c := _room_center(room)
			n += 1
			if cells.has(c):
				bad.append("%s|%s|%s" % [hid, String(room["name"]), str(c)])
	_ck("Z2_OPEN_ROOM_OUT", bad.is_empty(), "%d 个户外房间中心判户外%s" % [n, _tail(bad)])

	var bad2: Array = []
	var n2 := 0
	for pair in [["shen_a5", Vector2i(16, 18)], ["shen_a5", Vector2i(12, 18)],
			["shen_a5", Vector2i(24, 18)], ["shen_a3", Vector2i(7, 17)],
			["shen_a3", Vector2i(10, 17)], ["shen_a3", Vector2i(13, 17)],
			["school", Vector2i(18, 23)]]:
		var hpos := _pos_of(String(pair[0]))
		if hpos == Vector2.ZERO:
			continue
		tl.index = _frame_of(String(pair[0]))
		inst.call("_refresh_all")
		n2 += 1
		var who := _triggered(hpos, pair[1])
		if who != "":
			bad2.append("%s@%s<%s>" % [pair[0], str(pair[1]), who])
	_ck("Z2_OPEN_ROOM_RUNTIME", bad2.is_empty(), "%d 个户外格 interior_house=\"\"%s" % [n2, _tail(bad2)])


# ── Z3 操场非实体 + 户外 ──────────────────────────────────────
func _z3() -> void:
	var data: Dictionary = HouseShape.house("school")
	var field: Variant = null
	for room in HouseShape.room_rects(data, Vector2.ZERO):
		if String(room["color_key"]) == "field":
			field = room
	if field == null:
		_ck("Z3_FIELD_NO_SOLID", false, "school 找不到 field 房间")
		return
	var rr: Rect2 = (field as Dictionary)["rect"]
	var solid: Array = HouseShape.solid_rects(data, Vector2.ZERO)
	var hit: Array = []
	var n := 0
	for j in range(int(rr.position.y / TILE), int((rr.position.y + rr.size.y) / TILE)):
		for i in range(int(rr.position.x / TILE), int((rr.position.x + rr.size.x) / TILE)):
			n += 1
			if _solid_at(solid, Vector2i(i, j)):
				hit.append(Vector2i(i, j))
	var cells: Dictionary = world.call("_interior_cells_of", data)
	var center := _room_center(field)
	_ck("Z3_FIELD_NO_SOLID", hit.is_empty(), "%d 格操场无实体墙%s" % [n, _tail(hit)])
	_ck("Z3_FIELD_OUTDOOR", not cells.has(center), "操场中心 %s 判户外" % str(center))


# ── Z4 拆墙格不再是缝 ─────────────────────────────────────────
func _z4() -> void:
	var bad: Array = []
	var data5: Dictionary = HouseShape.house("shen_a5")
	var cells5: Dictionary = world.call("_interior_cells_of", data5)
	for c in [Vector2i(14, 18), Vector2i(22, 18), Vector2i(14, 17), Vector2i(22, 15),
			Vector2i(14, 21), Vector2i(22, 21)]:
		if cells5.has(c):
			bad.append("shen_a5 拆墙格 %s 仍判室内" % str(c))
	var data3: Dictionary = HouseShape.house("shen_a3")
	var cells3: Dictionary = world.call("_interior_cells_of", data3)
	for c in [Vector2i(9, 17), Vector2i(18, 17), Vector2i(9, 20), Vector2i(18, 20)]:
		if cells3.has(c):
			bad.append("shen_a3 拆墙格 %s 仍判室内" % str(c))
	_ck("Z4_GAP_CELLS_OUT", bad.is_empty(), "拆墙格不再判室内%s" % _tail(bad))

	# 数据层：天井横穿带（x12..24, y=18）整条都该是户外；shen_a3 同理
	var band5 := 0
	for i in range(12, 25):
		if cells5.has(Vector2i(i, 18)):
			band5 += 1
	var band3 := 0
	for i in range(6, 22):
		if cells3.has(Vector2i(i, 17)):
			band3 += 1
	_ck("Z4_BAND_NO_INNER", band5 == 0 and band3 == 0,
		"shen_a5 横穿带室内格=%d / shen_a3=%d" % [band5, band3])

	# 运行时：真实 refresh_interior 走一遍，翻转必须 0
	var bad3: Array = []
	var n := 0
	var h5 := _pos_of("shen_a5")
	if h5 != Vector2.ZERO:
		tl.index = _frame_of("shen_a5")
		inst.call("_refresh_all")
		var c5 := _trace(h5, Vector2i(12, 18), Vector2i(24, 18))
		n += 1
		if c5 != 0:
			bad3.append("shen_a5 天井横穿翻转 %d 次" % c5)
		var c5v := _trace(h5, Vector2i(17, 12), Vector2i(17, 24))
		n += 1
		if c5v != 0:
			bad3.append("shen_a5 天井纵穿翻转 %d 次" % c5v)
	var h3 := _pos_of("shen_a3")
	if h3 != Vector2.ZERO:
		tl.index = _frame_of("shen_a3")
		inst.call("_refresh_all")
		var c3 := _trace(h3, Vector2i(6, 17), Vector2i(21, 17))
		n += 1
		if c3 != 0:
			bad3.append("shen_a3 连廊横穿翻转 %d 次" % c3)
	_ck("Z4_SWEEP_NO_FLIP", bad3.is_empty(), "%d 条户外穿行翻转 0 次%s" % [n, _tail(bad3)])


# ── Z5 各栋独立不串味 ────────────────────────────────────────
func _z5() -> void:
	var bad: Array = []
	var n := 0
	for info in _placements():
		var sid := String(info["id"])
		var hpos: Vector2 = info["pos"]
		var fi := int(info["frame"])
		var data: Dictionary = HouseShape.house(sid)
		if data.is_empty() or HouseShape.is_roofless(data):
			continue
		tl.index = fi
		inst.call("_refresh_all")
		for room in HouseShape.room_rects(data, Vector2.ZERO):
			if _is_open(room):
				continue
			var c := _room_center(room)
			n += 1
			var who := _triggered(hpos, c)
			if who != sid:
				bad.append("%s|%s|%s<%s>" % [sid, String(room["name"]), str(c), who])
	_ck("Z5_NO_CROSSTALK", bad.is_empty(),
		"摆放 %d 栋 / %d 个房心各归其栋%s" % [_placements().size(), n, _tail(bad)])


# ── 工具 ─────────────────────────────────────────────────────
func _ids() -> Array:
	var ids: Array = HouseShape.load_all().keys()
	ids.sort()
	return ids


## 户外房间：色键 yard/field，或露天廊（连廊 / 凹廊）。
## **走廊不算户外**：学校 [17,1,19,8] 那道走廊夹在两间教室之间、有屋顶，是室内过道；
## 旧口径按「名字含廊」一刀切把它判成户外，导致学校内部每道房门都触发镜头缩放。
## 与 `scripts/world_view.gd` 的 `_is_open_room()` 必须同一口径。
func _is_open(room: Dictionary) -> bool:
	var ck := String(room.get("color_key", ""))
	if ck == "yard" or ck == "field":
		return true
	var nm := String(room.get("name", ""))
	return nm.contains("连廊") or nm.contains("凹廊")


## 房间矩形的中心格（lot 局部格坐标 = 数据里的 room 坐标）。
func _room_center(room: Dictionary) -> Vector2i:
	var rr: Rect2 = room["rect"]
	var x0 := int(round(rr.position.x / TILE))
	var y0 := int(round(rr.position.y / TILE))
	var x1 := int(round((rr.position.x + rr.size.x) / TILE)) - 1
	var y1 := int(round((rr.position.y + rr.size.y) / TILE)) - 1
	return Vector2i((x0 + x1) / 2, (y0 + y1) / 2)


func _solid_at(solid: Array, c: Vector2i) -> bool:
	var p := (Vector2(c) + Vector2(0.5, 0.5)) * TILE
	for r in solid:
		var rr: Rect2 = r
		if rr.has_point(p):
			return true
	return false


func _triggered(hpos: Vector2, cell: Vector2i) -> String:
	var p := hpos + (Vector2(cell) + Vector2(0.5, 0.5)) * TILE
	world.set_player_pos(p)
	world.call("refresh_interior")
	return String(world.get("interior_house"))


## 沿 a→b（格坐标，同 y 或同 x）每 1/4 格走一步，统计 interior_house 翻转次数。
func _trace(hpos: Vector2, a: Vector2i, b: Vector2i) -> int:
	var steps := maxi(int(absf(float(b.x - a.x)) + absf(float(b.y - a.y))), 1) * 4
	var last := ""
	var changes := 0
	for i in steps + 1:
		var t := float(i) / float(steps)
		var c := Vector2(a) + (Vector2(b) - Vector2(a)) * t
		var p := hpos + (c + Vector2(0.5, 0.5)) * TILE
		world.set_player_pos(p)
		world.call("refresh_interior")
		var now := String(world.get("interior_house"))
		if i == 0:
			last = now
		elif now != last:
			changes += 1
			last = now
	return changes


## 所有「在某一帧里被摆出来」的房：[{id, pos, frame}]
func _placements() -> Array:
	var out: Array = []
	var seen := {}
	var nframes: int = (tl.frames as Array).size()
	for fi in nframes:
		tl.index = fi
		inst.call("_refresh_all")
		for sd in tl.current().shapes:
			var d: Dictionary = sd
			if String(d.get("type", "")) != "house":
				continue
			var sid := String(d.get("id", ""))
			if seen.has(sid):
				continue
			seen[sid] = true
			var sp: Array = d.get("pos", [0, 0])
			out.append({"id": sid, "pos": Vector2(float(sp[0]), float(sp[1])), "frame": fi})
	return out


func _frame_of(id: String) -> int:
	for p in _placements():
		if String(p["id"]) == id:
			return int(p["frame"])
	return 0


func _pos_of(id: String) -> Vector2:
	for p in _placements():
		if String(p["id"]) == id:
			return p["pos"]
	return Vector2.ZERO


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