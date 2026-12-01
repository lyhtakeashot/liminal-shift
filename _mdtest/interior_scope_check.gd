extends SceneTree

## 室内取景口径门禁（2026-12-01 interior-scope）：S1–S3。
##
## 用户实测（原话）：「摄像头缩放的 bug 出现在门的位置。学校的大门被判定为室内了，但是操场
## 是室外啊，这应该是 bug 的由来。学校进行缩放的时候，应该不管操场。」
##
##   S1 学校大门（D(18,18)）：从操场一格一格往北走，**门格不算室内**；跨过门格、踏进门厅
##      的第一格立刻进室内（不留「进了门厅还当户外」的缝），反向走出也立刻交回户外；
##   S2 学校取景框（= 缩放的口径）只算室内房间：操场格心不在框内，室内格心全在框内；
##   S3 其余 17 栋：取景框尺寸 / 室内格数与基线表逐位一致，且每栋自己的户外房间（院子 /
##      操场）格心都不在取景框内 —— 即「取景只算室内」这条口径对每栋都成立。
##
## 跑：cmd /c "lab\_run.cmd lab\_scope.txt -s res://_mdtest/interior_scope_check.gd"
## 看末行 `INTERIOR_SCOPE_DONE fails=N checks=M`。

const HouseShape = preload("res://scripts/house_shape.gd")
const TILE := 32.0
const VIEW := Vector2(1280, 720)

const FRAME_A5 := 4                              # a5_2026：school 与 market 都在这一帧
const SCHOOL_POS := Vector2(896, 1920)           # school 的 hpos（frames.json）
const GATE_CELL := Vector2i(18, 18)              # 学校大门 'D'
const LOBBY_CELL := Vector2i(18, 17)             # 门厅 '.'（大门内侧第一格）
const FIELD_CELL := Vector2i(18, 20)             # 操场 '.'（大门外侧）

## 其余 17 栋：{id: [框宽, 框高, 室内格数]}（2026-12-01 基线，改前后必须一致）
const BASELINE := {
	"mill_a1": [544, 448, 103],
	"shen_a1": [544, 448, 100],
	"zhou_house": [320, 288, 22],
	"lu_house": [544, 448, 100],
	"mill_a2": [544, 448, 91],
	"shen_a2": [800, 608, 207],
	"zhou_a2": [320, 288, 22],
	"lu_a2": [544, 448, 100],
	"mill_a3": [480, 448, 86],
	"shen_a3": [960, 832, 312],
	"zhou_a3": [320, 288, 22],
	"market": [1408, 992, 868],
	"shen_a4": [1088, 1120, 542],
	"zhou_a4": [672, 448, 128],
	"zheng_a4": [544, 448, 96],
	"shen_a5": [1088, 1120, 542],
	"toyshop": [736, 640, 242],
}

var fails := 0
var checks := 0
var inst: Node
var tl
var world: Control
var cam: Node2D


func _initialize() -> void:
	await process_frame
	var scene: PackedScene = load("res://scenes/main.tscn")
	if scene == null:
		print("SCENE_MISSING")
		quit(1)
		return
	inst = scene.instantiate()
	root.add_child(inst)
	for i in 6:
		await process_frame
	tl = inst.get("tl")
	world = inst.get_node_or_null("CameraRig/WorldView")
	cam = inst.get_node_or_null("CameraRig")
	if tl == null or world == null or cam == null:
		print("SCENE_BROKEN tl=%s world=%s cam=%s" % [str(tl), str(world), str(cam)])
		print("INTERIOR_SCOPE_DONE fails=99 checks=0")
		quit(0)
		return
	cam.set_process(false)

	await _s1_gate_walk()
	await _s2_school_frame()
	await _s3_other_houses()

	print("INTERIOR_SCOPE_DONE fails=%d checks=%d" % [fails, checks])
	quit(0)


# ── S1 大门：门格不算室内，跨过去立刻算 ───────────────────────────────
func _s1_gate_walk() -> void:
	tl.index = FRAME_A5
	inst.call("_refresh_all")
	var door_w := SCHOOL_POS + (Vector2(GATE_CELL) + Vector2(0.5, 0.5)) * TILE
	var lobby_w := SCHOOL_POS + (Vector2(LOBBY_CELL) + Vector2(0.5, 0.5)) * TILE
	var field_w := SCHOOL_POS + (Vector2(FIELD_CELL) + Vector2(0.5, 0.5)) * TILE

	# ① 三个站位各是什么
	world.set_player_pos(door_w)
	world.call("refresh_interior")
	var at_door := String(world.get("interior_house"))
	_ck("S1a_GATE_NOT_INTERIOR", at_door == "",
		"门格 %s（世界 %s）interior_house=「%s」（须为户外）" % [
			str(GATE_CELL), str(door_w), at_door])

	world.set_player_pos(lobby_w)
	world.call("refresh_interior")
	var at_lobby := String(world.get("interior_house"))
	_ck("S1b_LOBBY_IS_INTERIOR", at_lobby.begins_with("school"),
		"门厅格 %s → interior_house=「%s」" % [str(LOBBY_CELL), at_lobby])

	world.set_player_pos(field_w)
	world.call("refresh_interior")
	var at_field := String(world.get("interior_house"))
	_ck("S1c_FIELD_NOT_INTERIOR", at_field == "",
		"操场格 %s → interior_house=「%s」" % [str(FIELD_CELL), at_field])

	# ② 2px 一档从操场往北走：室内开关只允许在「门格北缘」翻一次，中间不留缝
	#    门格 = 格 y ∈ [18,19)，门厅 = [17,18)；以 hpos 为原点的局地像素 y。
	var y_from := (float(FIELD_CELL.y) + 0.5) * TILE     # 操场格心
	var y_to := (float(LOBBY_CELL.y) + 0.5) * TILE       # 门厅格心
	var flips := 0
	var bad_gap: Array = []
	var bad_leak: Array = []
	var last_inside := false
	var y := y_from
	while y >= y_to:
		world.set_player_pos(SCHOOL_POS + Vector2(18.5 * TILE, y))
		world.call("refresh_interior")
		var inside := String(world.get("interior_house")).begins_with("school")
		var cy := int(floor(y / TILE))
		if inside != last_inside:
			flips += 1
			# 翻成室内的那一档必须已经踩进门厅格（cy ≤ 17）；翻成户外必须已退回门格（cy ≥ 18）
			if inside and cy > LOBBY_CELL.y:
				bad_leak.append("y=%.0f cy=%d" % [y, cy])
			if not inside and cy < GATE_CELL.y:
				bad_gap.append("y=%.0f cy=%d" % [y, cy])
			last_inside = inside
		y -= 2.0
	_ck("S1d_ONE_CLEAN_FLIP", flips == 1 and bad_gap.is_empty() and bad_leak.is_empty(),
		"2px 一档从操场走到门厅：室内开关翻 %d 次（应为 1）、漏缝=%s、抢跑=%s" % [
			flips, str(bad_gap), str(bad_leak)])

	# ③ 掀屋顶口径没被牵连：'D'/'G' 仍在 _build_inside_cells 里（_draw_* 用）
	var sdata: Dictionary = HouseShape.house("school")
	var roof_cells: Dictionary = world.call("_inside_cells_of", sdata)
	_ck("S1e_ROOF_CELLS_KEEP_DOORS",
		roof_cells.has(GATE_CELL), "掀屋顶口径仍含门格 %s（%d 格）" % [
			str(GATE_CELL), roof_cells.size()])

	# ④ camera_rig 认下的取景框 = world 的室内框（缩放与黑幕同一个口径）
	cam.call("_sync_interior_limit")
	world.set_player_pos(lobby_w)
	world.call("refresh_interior")
	cam.call("_sync_interior_limit")
	var limit: Rect2 = cam.get("interior_limit")
	var frame: Rect2 = world.call("interior_lot_rect")
	_ck("S1f_CAM_LIMIT_EQUALS_FRAME", limit == frame,
		"camera.interior_limit=%s world 室内框=%s" % [str(limit), str(frame)])


# ── S2 学校取景框只算室内：操场格心不在框内 ───────────────────────────
func _s2_school_frame() -> void:
	tl.index = FRAME_A5
	inst.call("_refresh_all")
	world.set_player_pos(SCHOOL_POS + (Vector2(LOBBY_CELL) + Vector2(0.5, 0.5)) * TILE)
	world.call("refresh_interior")
	var frame: Rect2 = world.call("interior_lot_rect")
	var cells: Dictionary = world.call("_interior_cells_of", HouseShape.house("school"))
	var sdata: Dictionary = HouseShape.house("school")

	var field_centers: Array = []
	var bad_field: Array = []
	for r in HouseShape.room_rects(sdata, SCHOOL_POS):
		var room: Dictionary = r
		if not _is_outdoor(String(room.get("color_key", ""))):
			continue
		var rr: Rect2 = room["rect"]
		var c := rr.position + rr.size * 0.5
		field_centers.append(c)
		if frame.has_point(c):
			bad_field.append("%s@%s" % [String(room.get("name", "?")), str(c)])
	_ck("S2a_NO_OUTDOOR_IN_FRAME", not field_centers.is_empty() and bad_field.is_empty(),
		"户外房间 %d 个，取景框 %s 内命中 %s" % [
			field_centers.size(), str(frame), str(bad_field)])

	var bad_miss: Array = []
	var x0 := 1 << 30
	var y0 := 1 << 30
	var x1 := -(1 << 30)
	var y1 := -(1 << 30)
	for c in cells.keys():
		var cc: Vector2i = c
		x0 = mini(x0, cc.x)
		y0 = mini(y0, cc.y)
		x1 = maxi(x1, cc.x)
		y1 = maxi(y1, cc.y)
		var w := SCHOOL_POS + (Vector2(cc) + Vector2(0.5, 0.5)) * TILE
		if not frame.has_point(w):
			bad_miss.append(str(cc))
	_ck("S2b_FRAME_COVERS_ALL_INDOOR_CELLS",
		bad_miss.is_empty() and frame.size.x >= float(x1 - x0 + 1) * TILE \
			and frame.size.y >= float(y1 - y0 + 1) * TILE,
		"室内 %d 格 bbox=[%d..%d]x[%d..%d] 框=%s 漏在框外=%s" % [
			cells.size(), x0, x1, y0, y1, str(frame), str(bad_miss)])

	# 操场那条带（field 房间）：取四角格心 + 中心格心，一个都不能进框
	var outside_ok := true
	for r in HouseShape.room_rects(sdata, SCHOOL_POS):
		var room: Dictionary = r
		if String(room.get("color_key", "")) != "field":
			continue
		var rr: Rect2 = room["rect"]
		var pts: Array = [
			rr.position + Vector2(TILE * 0.5, TILE * 0.5),
			rr.position + Vector2(rr.size.x - TILE * 0.5, TILE * 0.5),
			rr.position + Vector2(TILE * 0.5, rr.size.y - TILE * 0.5),
			rr.position + Vector2(rr.size.x - TILE * 0.5, rr.size.y - TILE * 0.5),
			rr.position + rr.size * 0.5]
		for p in pts:
			if frame.has_point(p):
				outside_ok = false
	_ck("S2c_FIELD_CORNERS_OUTSIDE", outside_ok,
		"操场四角格心都不在取景框 %s 内=%s" % [str(frame), str(outside_ok)])

	var z := float(cam.call("_zoom_for", frame))
	_ck("S2d_ZOOM_FROM_FRAME", is_equal_approx(z, clampf(minf(
			VIEW.x / (frame.size.x + 128.0), VIEW.y / (frame.size.y + 128.0)), 0.55, 1.0)),
		"框 %s（%.0fx%.0f px）⇒ 倍率 %.4f" % [str(frame), frame.size.x, frame.size.y, z])


# ── S3 其余 17 栋行为不变 ─────────────────────────────────────────────
func _s3_other_houses() -> void:
	var bad_a: Array = []
	var bad_b: Array = []
	var bad_c: Array = []
	var n := 0
	for info in _placements():
		var sid := String(info["id"])
		if sid == "school":
			continue
		var hpos: Vector2 = info["pos"]
		tl.index = int(info["frame"])
		inst.call("_refresh_all")
		var data: Dictionary = HouseShape.house(sid)
		if HouseShape.is_roofless(data):
			continue                      # 掀屋顶的房子没有室内视图，不在口径内
		if not BASELINE.has(sid):
			bad_c.append("%s 不在基线表" % sid)
			continue
		var cells: Dictionary = world.call("_interior_cells_of", data)
		if cells.is_empty():
			bad_a.append("%s 室内格为空" % sid)
			continue
		var probe_cell: Vector2i = Vector2i(1 << 30, 0)
		var bx0 := 1 << 30
		var by0 := 1 << 30
		var bx1 := -(1 << 30)
		var by1 := -(1 << 30)
		for c in cells.keys():
			var cc: Vector2i = c
			if cc.x < probe_cell.x:
				probe_cell = cc
			bx0 = mini(bx0, cc.x)
			by0 = mini(by0, cc.y)
			bx1 = maxi(bx1, cc.x)
			by1 = maxi(by1, cc.y)
		world.set_player_pos(hpos + (Vector2(probe_cell) + Vector2(0.5, 0.5)) * TILE)
		world.call("refresh_interior")
		if String(world.get("interior_house")) != sid:
			bad_b.append("%s 站位没进这栋（%s）" % [sid, str(world.get("interior_house"))])
			continue
		var frame: Rect2 = world.call("interior_lot_rect")
		n += 1
		var base: Array = BASELINE[sid]
		if int(frame.size.x) != int(base[0]) or int(frame.size.y) != int(base[1]):
			bad_a.append("%s 框 %s≠%dx%d" % [sid, str(frame.size), int(base[0]), int(base[1])])
		if cells.size() != int(base[2]):
			bad_a.append("%s 格数 %d≠%d" % [sid, cells.size(), int(base[2])])
		# 框只能由「室内格包围盒 + 64px 留白」得出来：往内收可以（让开户外房间），
		# 往外撑一根头发都不行 —— 撑出去就说明 lot / 户外区又混进取景口径了。
		var grown := Rect2(hpos + Vector2(bx0, by0) * TILE,
			Vector2(bx1 - bx0 + 1, by1 - by0 + 1) * TILE).grow(64.0)
		if not grown.encloses(frame):
			bad_b.append("%s 框 %s 超出室内包围盒+64 %s" % [sid, str(frame), str(grown)])
		for c in cells.keys():
			var cw := hpos + (Vector2(c as Vector2i) + Vector2(0.5, 0.5)) * TILE
			if not frame.has_point(cw):
				bad_b.append("%s 室内格 %s 在框外" % [sid, str(c)])
				break
	_ck("S3a_FRAME_AND_CELLS_UNCHANGED", bad_a.is_empty(),
		"其余 %d 栋：框/格数与基线不符 %s" % [n, str(bad_a)])
	_ck("S3b_FRAME_FROM_INDOOR_CELLS_ONLY", bad_b.is_empty(),
		"其余 %d 栋：户外房间掺进取景框 / 室内格漏框 %s" % [n, str(bad_b)])
	_ck("S3c_ALL_PLACED_COVERED", bad_c.is_empty() and n == BASELINE.size(),
		"覆盖 %d / 基线 %d 栋，缺=%s" % [n, BASELINE.size(), str(bad_c)])


# ── 工具 ─────────────────────────────────────────────────────────────
static func _is_outdoor(key: String) -> bool:
	return key == "yard" or key == "field"


func _placements() -> Array:
	var out: Array = []
	var seen := {}
	for fi in (tl.frames as Array).size():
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


func _ck(name: String, ok: bool, detail: String) -> void:
	checks += 1
	if not ok:
		fails += 1
	print("%s %s  %s" % ["PASS" if ok else "FAIL", name, detail])