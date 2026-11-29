extends SceneTree

## 拆墙/门洞语义（2026-11-29）的两张实机截图：
##   v_a3_lu_gate.png    a3 · 陆家 lu_a3：人从**院门**走进去，站在门内侧往里一格的屋里
##   v_a3_mill_hole.png  a3 · 磨坊 mill_a3：人从**拆墙那一排**（row 5 的 demolished 格）走进去
##
## 位置全部按 houses_data.json 现算（门格 'G' / 拆墙格 demolished → 找相邻的 interior '.'），
## 不写死坐标；选点顺带断言 solid_free()，站不住就换一个候选并打印原因。
##
## 跑法（窗口模式，别加 --headless，否则拿不到真实帧）：
##   cmd /c "\"<godot>\" --path . -s res://lab/_door_shot2.gd > lab\_out_door_shot2.txt 2>&1"

const HouseShape = preload("res://scripts/house_shape.gd")
const Timeline = preload("res://scripts/timeline.gd")
const FrameData = preload("res://scripts/frame_data.gd")

const OUT_DIR := "res://lab/_shots"
const TILE := 32.0

var main: Node = null


func _initialize() -> void:
	_run()


func _wait(sec: float) -> void:
	var t0 := Time.get_ticks_usec()
	while Time.get_ticks_usec() - t0 < int(sec * 1000000.0):
		await process_frame


func _shot(fname: String) -> void:
	await RenderingServer.frame_post_draw
	var img := root.get_texture().get_image()
	img.save_png(OUT_DIR + "/" + fname)
	print("SHOT " + fname + " " + str(img.get_size()))


## 房里（grid 内）某个 '.' 格 → 世界坐标中心。
func _center(pos: Vector2, cell: Vector2i) -> Vector2:
	return pos + Vector2(cell) * TILE + Vector2(TILE, TILE) * 0.5


## 与 cell 相邻（四向）的 interior '.' 格；优先挑「离 lot 中心更近」的那个，
## 这样人一定站在屋内而不是院子外沿。
func _adj_interior(grid: Array, cell: Vector2i) -> Array:
	var out: Array = []
	for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
		var c: Vector2i = cell + d
		if c.y < 0 or c.y >= grid.size():
			continue
		var row := String(grid[c.y])
		if c.x < 0 or c.x >= row.length():
			continue
		if row[c.x] == ".":
			out.append(c)
	return out


func _cells_of(grid: Array, ch: String) -> Array:
	var out: Array = []
	for y in grid.size():
		var row := String(grid[y])
		for x in row.length():
			if row[x] == ch:
				out.append(Vector2i(x, y))
	return out


## 在一栋房的候选「落脚格」里挑一个 solid_free 的，返回 {cell, at, why}。
func _pick(tl, data: Dictionary, pos: Vector2, cands: Array, label: String) -> Dictionary:
	var grid: Array = HouseShape.grid_of(data)
	var rejected: Array = []
	for c in cands:
		var at := _center(pos, c)
		if tl.solid_free(at):
			return {"cell": c, "at": at, "why": "ok"}
		rejected.append("%s@%s" % [str(c), str(at.round())])
	print("  [%s] %d 个候选全部站不住：%s" % [label, cands.size(), str(rejected)])
	return {"cell": Vector2i(-1, -1), "at": Vector2.ZERO, "why": "blocked"}


func _run() -> void:
	await process_frame
	main = load("res://scenes/main.tscn").instantiate()
	root.add_child(main)
	await _wait(0.4)

	# 时间轴默认在最后一帧（A5=4），先退到 a3_1976（index 2）
	while int(main.tl.index) > 2:
		main.tl.step_time(-1)
	await _wait(0.2)
	print("FRAME=%s index=%d CHAR_RADIUS=%.1f" % [
		String(main.tl.current().id), int(main.tl.index), FrameData.CHAR_RADIUS])

	# ---- ① 陆家 lu_a3：院门走进去
	var lu := HouseShape.house("lu_a3")
	var lu_pos := _pos_of(2, "lu_a3")
	var lugrid: Array = HouseShape.grid_of(lu)
	var gates := _cells_of(lugrid, "G")
	print("  lu_a3 pos=%s %d 个院门格 %s" % [str(lu_pos), gates.size(), str(gates)])
	var lu_cands: Array = []
	for g in gates:
		for c in _adj_interior(lugrid, g):
			lu_cands.append(c)
	var lu_pick := _pick(main.tl, lu, lu_pos, lu_cands, "lu_a3 门内侧")
	if String(lu_pick["why"]) == "ok":
		main.tl.char_pos = lu_pick["at"]
		print("  lu_a3 落点 cell=%s at=%s（门内一格）" % [
			str(lu_pick["cell"]), str((lu_pick["at"] as Vector2).round())])
		await _wait(1.0)
		await _shot("v_a3_lu_gate.png")

	# ---- ② 磨坊 mill_a3：从拆墙那一排走进去
	var mill := HouseShape.house("mill_a3")
	var mill_pos := _pos_of(2, "mill_a3")
	var mgrid: Array = HouseShape.grid_of(mill)
	var holes: Array = []
	for da in mill.get("demolished", []):
		holes.append(Vector2i(int(da[0]), int(da[1])))
	print("  mill_a3 pos=%s %d 个拆墙格 %s" % [str(mill_pos), holes.size(), str(holes)])
	var mill_cands: Array = []
	for hc in holes:
		for c in _adj_interior(mgrid, hc):
			if not mill_cands.has(c):
				mill_cands.append(c)
	var mill_pick := _pick(main.tl, mill, mill_pos, mill_cands, "mill_a3 拆墙内侧")
	if String(mill_pick["why"]) == "ok":
		main.tl.char_pos = mill_pick["at"]
		print("  mill_a3 落点 cell=%s at=%s（拆墙内侧一格）" % [
			str(mill_pick["cell"]), str((mill_pick["at"] as Vector2).round())])
		await _wait(1.0)
		await _shot("v_a3_mill_hole.png")

	# ---- ②b 再补一张：人**直接站在豁口那一格里**（画面里这格原本是墙）
	var gap_pick := _pick(main.tl, mill, mill_pos, holes, "mill_a3 豁口格")
	if String(gap_pick["why"]) == "ok":
		main.tl.char_pos = gap_pick["at"]
		print("  mill_a3 豁口落点 cell=%s at=%s（拆墙格本身）" % [
			str(gap_pick["cell"]), str((gap_pick["at"] as Vector2).round())])
		await _wait(1.0)
		await _shot("v_a3_mill_gap.png")

	print("DOOR_SHOT2_DONE")
	quit(0)


## 从当前帧的 shapes 里取某栋房的 pos（与 timeline 用的是同一份数据）。
func _pos_of(fi: int, hid: String) -> Vector2:
	for s in main.tl.frames[fi].shapes:
		var sd: Dictionary = s
		if String(sd.get("type", "")) == "house" and String(sd.get("id", "")) == hid:
			var sp: Array = sd.get("pos", [0, 0])
			return Vector2(float(sp[0]), float(sp[1]))
	return Vector2.ZERO