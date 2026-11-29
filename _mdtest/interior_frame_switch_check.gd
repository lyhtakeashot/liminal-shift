extends SceneTree

## 室内切帧门禁（2026-11-29 lead 三次定稿，house-spec §8.0 第 3 条，提交 5702997）：
## **室内可以切帧，而且切帧时玩家不退出室内。**
##
## 四条断言：
##   F1 屋内按时间轴 ⇒ 仍在室内视图（interior_house 从 shen_a3 变 shen_a4）；
##   F2 玩家坐标**一像素不动**（`tl.char_pos` 严格相等，不受 timeline 的「就近可站格」吸附）；
##   F3 室内换成了新帧那一栋：world.frame.id / interior_house / 挖空矩形全部是新帧的几何
##      （家具由 world_view 每帧现读 HouseShape.house(interior_house)，家具数 51 → 76）；
##   F4 兜底：切到的那一帧这块地皮**没有房子**（mill_a3 只在 F2）⇒ 退出室内、坐标仍是原坐标。
##
## ⚠️ 必须窗口模式跑（要真实帧 + 像素）：
##    cmd /c "lab\_shot.cmd lab_x.txt --path . -s res://_mdtest/interior_frame_switch_check.gd"

const VIEW := Vector2(1280, 720)
const TILE := 32.0
const HouseShape = preload("res://scripts/house_shape.gd")

## 沈家（shen_a3/shen_a4 同址 (384,416)）：两帧都存在的房子，用来验「留室内 + 跟着刷新」。
const SHEN_POS := Vector2(384, 416)
## (640,640) 同时落在 shen_a3 的 wing[0,0,28,12] 与 shen_a4 的 wing[2,2,32,13] 里。
const P_SHEN := Vector2(640, 640)

## 磨坊（mill_a3 只在 F2；F3 这块地皮没有房子）：用来验兜底。
const MILL_POS := Vector2(1536, 512)
const P_MILL := Vector2(1790, 800)

var fails := 0


func _initialize() -> void:
	await process_frame
	var scene: PackedScene = load("res://scenes/main.tscn")
	var inst := scene.instantiate()
	root.add_child(inst)
	for i in 6:
		await process_frame

	var tl = inst.get("tl")
	var cam: Node2D = inst.get_node("CameraRig")
	var world: Control = inst.get_node("CameraRig/WorldView")
	if tl == null or world == null or cam == null:
		print("SCENE_BROKEN tl=%s cam=%s world=%s" % [str(tl), str(cam), str(world)])
		print("INTERIOR_FRAME_SWITCH_DONE fails=99")
		quit(0)
		return

	# ── F1/F2/F3 沈家：室内切 F2 → F3（shen_a3 → shen_a4）──────────
	tl.index = 2
	await _place(inst, tl, P_SHEN)
	var before_house := String(world.get("interior_house"))
	var before_frame := String(world.get("frame").id)
	var before_pos: Vector2 = tl.char_pos
	var before_player: Vector2 = (inst.get("player") as Node2D).position
	var before_hole: Rect2 = world.get("_iv_hole")
	var furn_old: int = HouseShape.furniture_rects(HouseShape.house("shen_a3"), SHEN_POS).size()
	print("BEFORE frame=%s house=%s pos=%s furn=%d hole=%s" % [
		before_frame, before_house, str(before_pos), furn_old, str(before_hole)])

	inst.call("_step_time", 1)      # 时间轴 +1 帧：F2 → F3
	for i in 6:
		await process_frame

	var after_house := String(world.get("interior_house"))
	var after_frame := String(world.get("frame").id)
	var after_pos: Vector2 = tl.char_pos
	var after_player: Vector2 = (inst.get("player") as Node2D).position
	var after_hole: Rect2 = world.get("_iv_hole")
	var furn_new: int = HouseShape.furniture_rects(HouseShape.house("shen_a4"), SHEN_POS).size()
	print("AFTER  frame=%s house=%s pos=%s furn=%d hole=%s" % [
		after_frame, after_house, str(after_pos), furn_new, str(after_hole)])

	_ck("F1_STILL_INTERIOR", bool(world.call("is_interior")) and after_house == "shen_a4",
		"was=%s now=%s is_interior=%s" % [
			before_house, after_house, str(world.call("is_interior"))])
	var dist := after_pos.distance_to(before_pos)
	_ck("F2_POS_UNCHANGED", after_pos == before_pos and dist == 0.0,
		"before=%s after=%s dist=%.4f" % [str(before_pos), str(after_pos), dist])
	_ck("F2b_PLAYER_NODE_IN_SYNC", after_player == before_player,
		"before=%s after=%s" % [str(before_player), str(after_player)])
	# 家具集合：世界现读的是新帧那一栋 ⇒ 数量必须从 51 变 76，且挖空矩形换成新帧的几何
	var hole_ok := after_hole != before_hole
	_ck("F3_FURNITURE_FROM_NEW_FRAME",
		after_frame == "a4_2001" and furn_new != furn_old and furn_new == 76 and hole_ok,
		"frame=%s furn %d→%d hole_changed=%s (%s → %s)" % [
			after_frame, furn_old, furn_new, str(hole_ok), str(before_hole), str(after_hole)])

	# ── F4 兜底：磨坊在 F3 地皮上没有房子 ⇒ 退出室内、坐标不动 ──────
	tl.index = 2
	await _place(inst, tl, P_MILL)
	var mill_before := String(world.get("interior_house"))
	var mill_pos: Vector2 = tl.char_pos
	inst.call("_step_time", 1)
	for i in 6:
		await process_frame
	var mill_after := String(world.get("interior_house"))
	var mill_pos_after: Vector2 = tl.char_pos
	var scale_now: Vector2 = cam.scale
	var lim: Rect2 = cam.get("interior_limit")
	var back_out := not bool(world.call("is_interior"))
	_ck("F4_FALLBACK_LEAVES_INTERIOR",
		mill_before == "mill_a3" and back_out and mill_after == ""
			and mill_pos_after == mill_pos,
		"before=%s now=%s frame=%s pos %s→%s scale=%s limit=%s" % [
			mill_before, mill_after, str(world.get("frame").id),
			str(mill_pos), str(mill_pos_after), str(scale_now), str(lim)])
	_ck("F4b_CAM_UNCLAMPED", scale_now == Vector2.ONE and lim.size == Vector2.ZERO,
		"scale=%s limit=%s" % [str(scale_now), str(lim)])

	print("INTERIOR_FRAME_SWITCH_DONE fails=%d" % fails)
	quit(0)


## 换站位 + 等相机/遮罩收敛（室内时相机由 camera_rig 自己夹进 lot，不在这里摆 offset）。
func _place(inst: Node, tl, pos: Vector2) -> void:
	tl.char_pos = pos
	inst.call("_refresh_all")
	for i in 8:
		await process_frame


func _ck(name: String, ok: bool, detail: String) -> void:
	if not ok:
		fails += 1
	print("%s %s  %s" % ["PASS" if ok else "FAIL", name, detail])