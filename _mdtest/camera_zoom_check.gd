extends SceneTree

## 室内自动缩放门禁（2026-12-01 cam-zoom）：Z1–Z5。
##
## 验的是 scripts/camera_rig.gd 里「按这栋房子的 lot 自动定倍率」这一层：
##   Z1 户外（含进/出时间轴）倍率恒 1.0、offset 与改前逐位相同（(1760,1440) 是改前基线）；
##   Z2 小房子（mill_a3，lot 576×544）室内倍率仍 1.0，offset 与改前逐位相同；
##   Z3 大房子（school_a5，lot 1216×960）倍率 <1.0，**地皮四边都落在视口内**（打印四边余量）；
##   Z4 缩放切换是 0.6s 缓动：scale.x 逐帧单调、单帧不跳变、末帧落定到目标；
##   Z5 镜头取景仍在这栋 lot 内（= interior_dark_check 的 O6 口径，按缩放折算）。
##
## 跑（headless 即可，全是相机状态，不取像素）：
##   cmd /c "lab\_run_one.cmd camera_zoom_check"
## 看末行 `CAMERA_ZOOM_DONE fails=0 checks=N`。
##
## ⚠️ 相机 `set_process(false)` 后**所有**推进都由本测试给（`_tick`），稳态可逐位复现；
##    跟 camera_axis_check.gd 同一套写法。
## ⚠️ 只读 `world_view` 的**公开**方法（`is_interior()` / `interior_lot_rect()`）与公开字段
##    `interior_house`，不碰它的私有成员（另一条线正在改 world_view.gd）。

const VIEW := Vector2(1280, 720)
const TILE := 32.0
const HouseShape = preload("res://scripts/house_shape.gd")

## 帧序：0=a1 1=a2 2=a3 3=a4 4=a5（见 data/frames.json 的 frames 顺序）。
const FRAME_A3 := 2
const FRAME_A5 := 4
## 户外：A3 主路一带，离四栋房子都远（camera_axis_check 的 P_OUT）。
const P_OUT := Vector2(2400, 1800)
## mill_a3 大间屋内（lot (1536,512) 576×544）。
const P_MILL_IN := Vector2(1790, 800)
## a5_2026 的 school 形状 pos（data/frames.json: {"type":"house","id":"school","pos":[896,1920]}）。
const SCHOOL_POS := Vector2(896, 1920)

var fails := 0
var checks := 0

var inst: Node
var cam: Node2D
var world: Control
var tl
var _school_player := Vector2.ZERO


func _initialize() -> void:
	await process_frame
	var scene: PackedScene = load("res://scenes/main.tscn")
	inst = scene.instantiate()
	root.add_child(inst)
	for i in 6:
		await process_frame

	tl = inst.get("tl")
	cam = inst.get_node("CameraRig")
	world = inst.get_node("CameraRig/WorldView")
	if tl == null or cam == null or world == null:
		print("SCENE_BROKEN tl=%s cam=%s world=%s" % [str(tl), str(cam), str(world)])
		print("CAMERA_ZOOM_DONE fails=99 checks=0")
		quit(0)
		return
	cam.set_process(false)

	var cmap: Dictionary = cam.get_script().get_script_constant_map()
	print("CONST INTERIOR_ZOOM=%.2f MIN=%.2f MARGIN=%.0f" % [
		float(cmap.get("INTERIOR_ZOOM", -1.0)),
		float(cmap.get("INTERIOR_ZOOM_MIN", -1.0)),
		float(cmap.get("INTERIOR_ZOOM_MARGIN", -1.0))])

	await _z1_outdoor()
	await _z2_small_house()
	await _z3_school()
	await _z4_transition()
	await _z5_camera_center()

	print("CAMERA_ZOOM_DONE fails=%d checks=%d" % [fails, checks])
	quit(0)


# ── Z1 户外：倍率恒 1.0，offset 逐位同改前 ────────────────────────────
func _z1_outdoor() -> void:
	await _go(FRAME_A3, P_OUT)
	var off: Vector2 = cam.get("offset")
	var sc: Vector2 = cam.get("scale")
	var limit: Rect2 = cam.get("interior_limit")
	var iz := float(cam.get("interior_zoom"))
	_ck("Z1a_OUTDOOR_SCALE_1",
		sc == Vector2.ONE and is_equal_approx(iz, 1.0) and limit.size.x == 0.0,
		"scale=%s interior_zoom=%.4f lot=%s house=%s" % [
			str(sc), iz, str(limit), str(world.get("interior_house"))])
	_ck("Z1b_OUTDOOR_OFFSET_LEGACY",
		off.is_equal_approx(Vector2(1760.0, 1440.0)) and cam.position == -off.floor(),
		"offset=%s position=%s 期望 offset=(1760.0, 1440.0)（改前基线）" % [
			str(off), str(cam.position)])

	# 进时间轴（户外路径：冻结当下 offset，不缩放）→ 退出（常规跟随回来）
	cam.call("set_time_mode", true)
	await _tick(40)
	var off_t: Vector2 = cam.get("offset")
	var sc_t: Vector2 = cam.get("scale")
	cam.call("set_time_mode", false)
	await _tick(40)
	var off_b: Vector2 = cam.get("offset")
	var sc_b: Vector2 = cam.get("scale")
	_ck("Z1c_OUTDOOR_TIME_AXIS_BITWISE",
		off_t == off and sc_t == Vector2.ONE and off_b.is_equal_approx(off) and sc_b == Vector2.ONE,
		"进时间轴=%s（改前相同=%s）scale=%s → 退出=%s scale=%s" % [
			str(off_t), str(off_t == off), str(sc_t), str(off_b), str(sc_b)])


# ── Z2 小房子：lot 放得下 ⇒ 不缩放，行为与改前逐位相同 ─────────────────
func _z2_small_house() -> void:
	await _go(FRAME_A3, P_MILL_IN)
	var lot: Rect2 = cam.get("interior_limit")
	var off: Vector2 = cam.get("offset")
	var sc: Vector2 = cam.get("scale")
	var iz := float(cam.get("interior_zoom"))
	_ck("Z2a_SMALL_HOUSE_NO_ZOOM",
		String(world.get("interior_house")) == "mill_a3"
			and is_equal_approx(iz, 1.0) and sc == Vector2.ONE,
		"house=%s lot=%s（%.0f×%.0f）interior_zoom=%.4f scale=%s" % [
			str(world.get("interior_house")), str(lot), lot.size.x, lot.size.y, iz, str(sc)])
	# 改前口径（`_clamp_interior` 在 zoom = 1 时）：lot 比视口小的轴居中、否则正常 clamp。
	# 这里用一段**独立重写**的算式，而不是去调 camera_rig 自己的函数，才验得出「没变」。
	var want := _legacy_interior_clamp(cam.call("_edge_ease", P_MILL_IN - VIEW * 0.5), lot)
	_ck("Z2b_SMALL_HOUSE_OFFSET_LEGACY",
		off.is_equal_approx(want) and cam.position == -off.floor(),
		"offset=%s position=%s 改前口径=%s（1 格 32px 未变）" % [
			str(off), str(cam.position), str(want)])


# ── Z3 学校：z < 1.0 且地皮四边都在视口内 ──────────────────────────────
func _z3_school() -> void:
	_school_player = await _find_inside("school", FRAME_A5, SCHOOL_POS)
	_ck("Z3a_SCHOOL_FOUND", _school_player != Vector2.ZERO,
		"player=%s house=%s frame=%s" % [
			str(_school_player), str(world.get("interior_house")), str(world.get("frame").id)])
	if _school_player == Vector2.ZERO:
		return

	await _go(FRAME_A5, _school_player)
	var lot: Rect2 = cam.get("interior_limit")
	var z := float(cam.get("interior_zoom"))
	var sc: Vector2 = cam.get("scale")
	# 任务书的公式：z = min(视口 / (lot + 四周各 64px))，夹 [0.55, 1.0]
	var want := clampf(minf(
		VIEW.x / (lot.size.x + 128.0),
		VIEW.y / (lot.size.y + 128.0)), 0.55, 1.0)
	_ck("Z3b_SCHOOL_ZOOMED",
		String(world.get("interior_house")).begins_with("school")
			and z < 1.0 and is_equal_approx(z, want) and is_equal_approx(sc.x, z),
		"house=%s lot=%s（%.0f×%.0f 格=%.1f×%.1f）interior_zoom=%.4f 公式=%.4f scale=%s" % [
			str(world.get("interior_house")), str(lot),
			lot.size.x / TILE, lot.size.y / TILE, lot.size.x, lot.size.y,
			z, want, str(sc)])

	# 屏幕坐标 = 世界坐标 * scale + cam.position（见 camera_rig.gd:_apply 的缩放分支）
	var tl_s: Vector2 = lot.position * z + cam.position
	var br_s: Vector2 = (lot.position + lot.size) * z + cam.position
	var ml := tl_s.x
	var mt := tl_s.y
	var mr := VIEW.x - br_s.x
	var mb := VIEW.y - br_s.y
	_ck("Z3c_SCHOOL_LOT_INSIDE_VIEW",
		ml > 0.0 and mt > 0.0 and mr > 0.0 and mb > 0.0,
		"四边余量 左=%.1f 右=%.1f 上=%.1f 下=%.1f px（都 >0 = 地皮整块在屏内）" % [ml, mr, mt, mb])


# ── Z4 缩放切换：0.6s 缓动，逐帧单调、不跳变 ──────────────────────────
func _z4_transition() -> void:
	if _school_player == Vector2.ZERO:
		_ck("Z4_SKIPPED", false, "Z3 没找到学校室内位置")
		return
	# 先回户外，scale 落回 1.0
	await _go(FRAME_A3, P_OUT)
	var before := float(cam.scale.x)
	# 一步踏进学校：之后逐帧记 scale.x
	tl.index = FRAME_A5
	tl.char_pos = _school_player
	inst.call("_refresh_all")
	await process_frame
	await process_frame

	var seq: Array = [float(cam.scale.x)]
	for i in 60:
		await _tick(1)
		seq.append(float(cam.scale.x))
	# 目标倍率要等第一帧 `_process` 认下 lot 之后才有值，所以循环完再读
	var target := float(cam.get("_zoom_target"))
	var max_step := 0.0
	var landed := -1
	for i in range(1, seq.size()):
		max_step = maxf(max_step, absf(float(seq[i]) - float(seq[i - 1])))
		if landed < 0 and is_equal_approx(float(seq[i]), target):
			landed = i

	var mono := true
	for i in range(1, seq.size()):
		if float(seq[i]) > float(seq[i - 1]) + 1e-6:
			mono = false
	var last := float(seq[seq.size() - 1])
	_ck("Z4a_SCALE_MONOTONIC", mono,
		"scale.x 共 %d 帧：%.4f → %.4f 单调不回升=%s" % [
			seq.size(), float(seq[0]), last, str(mono)])
	# 0.6s ≈ 36 帧、ease-out 第一帧就走约 8% 行程 ⇒ 单帧跳变必须远小于总行程
	var travel := absf(before - target)
	_ck("Z4b_SCALE_NO_JUMP", max_step <= 0.06 and landed >= 25,
		"最大单帧跳=%.4f（总行程 %.4f，占 %.1f%%）落定=%d 帧" % [
			max_step, travel, 100.0 * max_step / maxf(travel, 1e-6), landed])
	_ck("Z4c_SCALE_LANDS", is_equal_approx(last, target) and float(seq[0]) == before,
		"首帧=%.4f（进屋前 %.4f）末帧=%.4f 目标=%.4f" % [
			float(seq[0]), before, last, target])


# ── Z5 取景仍在这栋 lot 内（interior_dark_check O6 的口径）──────────────
func _z5_camera_center() -> void:
	# ① 缩放房子里：屏幕中心的世界坐标 = offset + VIEW/(2*zoom)。
	#    z=1 时它就退化成 O6 那句 `-cam.position + VIEW*0.5`。
	var mid: Vector2 = (cam.get("offset") as Vector2) + (cam.call("_view_half") as Vector2)
	var lot: Rect2 = cam.get("interior_limit")
	var z := float(cam.get("interior_zoom"))
	_ck("Z5a_CAM_CENTER_IN_LOT_ZOOMED", lot.has_point(mid),
		"屏幕中心世界坐标=%s lot=%s zoom=%.4f house=%s" % [
			str(mid), str(lot), z, str(world.get("interior_house"))])

	# ② 磨坊（z=1）：O6 的原始算式也必须仍成立
	await _go(FRAME_A3, P_MILL_IN)
	var o6_mid: Vector2 = (cam.get("position") as Vector2) * -1.0 + VIEW * 0.5
	var lot2: Rect2 = cam.get("interior_limit")
	_ck("Z5b_CAM_IN_LOT_MILL_1X", lot2.has_point(o6_mid),
		"O6 口径 mid=%s lot=%s（z=%.2f）" % [
			str(o6_mid), str(lot2), float(cam.get("interior_zoom"))])


# ── 工具 ────────────────────────────────────────────────────────────
## 站到 pos（frame 固定）→ 刷新 → 推 60 帧（跟随 1s 内落定、缩放 0.6s 落定）。
func _go(frame: int, pos: Vector2) -> void:
	tl.index = frame
	tl.char_pos = pos
	inst.call("_refresh_all")
	await process_frame
	await _tick(60)


## 手动推帧：相机 set_process(false)，一帧 = 一次 cam._process(1/60) + 一次场景帧。
func _tick(n: int) -> void:
	for i in n:
		cam.call("_process", 1.0 / 60.0)
		await process_frame


## 在 house 的屋体里找一格真的算「室内」的世界坐标。
## 屋体格子只读 `house_shape.house(id)["wings"]`（房子的数据），「算不算室内」问
## WorldView 的**公开** `is_interior()` —— 另一条线正在把院子/操场改成户外，
## 这样本用例不会因为他们的判定变化而红。
func _find_inside(house_id: String, frame: int, pos: Vector2) -> Vector2:
	tl.index = frame
	var d: Dictionary = HouseShape.house(house_id)
	if d.is_empty():
		print("FIND_MISSING house=%s" % house_id)
		return Vector2.ZERO
	var cand: Array = []
	for w in d.get("wings", []):
		var ww: Array = w
		cand.append(pos + Vector2(
			(float(ww[0]) + float(ww[2]) * 0.5) * TILE,
			(float(ww[1]) + float(ww[3]) * 0.5) * TILE))
	var lot: Array = d.get("lot", [0, 0, 0, 0])
	var cy := int(lot[1])
	while cy <= int(lot[3]) and cand.size() < 90:
		var cx := int(lot[0])
		while cx <= int(lot[2]) and cand.size() < 90:
			cand.append(pos + Vector2((float(cx) + 0.5) * TILE, (float(cy) + 0.5) * TILE))
			cx += 2
		cy += 2
	for p in cand:
		tl.char_pos = p
		inst.call("_refresh_all")
		await process_frame
		await process_frame
		if bool(world.call("is_interior")) and String(world.get("interior_house")).begins_with(house_id):
			print("FIND_INSIDE house=%s at=%s（试了 %d 格）" % [
				String(world.get("interior_house")), str(p), cand.find(p) + 1])
			return p
	print("FIND_INSIDE house=%s NOT FOUND（试了 %d 格）" % [house_id, cand.size()])
	return Vector2.ZERO


## 改前 `_clamp_interior` 的独立重写（zoom 恒 1）：用来当「逐位同改前」的对照物。
## 别改成去调 camera_rig 自己的函数 —— 那样改坏了两边一起坏，门禁就白设了。
func _legacy_interior_clamp(v: Vector2, lot: Rect2) -> Vector2:
	var cx := lot.position.x + lot.size.x * 0.5 - VIEW.x * 0.5
	if lot.size.x > VIEW.x:
		cx = clampf(v.x, lot.position.x, lot.position.x + lot.size.x - VIEW.x)
	var cy := lot.position.y + lot.size.y * 0.5 - VIEW.y * 0.5
	if lot.size.y > VIEW.y:
		cy = clampf(v.y, lot.position.y, lot.position.y + lot.size.y - VIEW.y)
	return Vector2(cx, cy)


func _ck(name: String, ok: bool, detail: String) -> void:
	checks += 1
	if not ok:
		fails += 1
	print("%s %s  %s" % ["PASS" if ok else "FAIL", name, detail])