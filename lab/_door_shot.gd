extends SceneTree
## 修门验收实机截图（a3_1976）：陆家院门内侧 + 磨坊账房内
## 跑：cmd /c "lab\_shot.cmd lab\_door_shot.txt --path . -s res://lab/_door_shot.gd"
const OUT_DIR := "res://lab/_shots"
var main: Node = null

func _initialize() -> void:
	_run()

func _wait(sec: float) -> void:
	var t0 := Time.get_ticks_usec()
	while Time.get_ticks_usec() - t0 < int(sec * 1000000.0):
		await process_frame

func _shot(fname: String) -> void:
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(OUT_DIR + "/" + fname)
	print("SHOT " + fname)

func _set_frame(i: int) -> void:
	while int(main.tl.index) > i:
		main.tl.step_time(-1)
	while int(main.tl.index) < i:
		main.tl.step_time(1)
	await _wait(0.5)

## 世界坐标直接落位（格心 = 格角 + 16），并回报该点可走性
func _stand(p: Vector2, tag: String) -> void:
	main.tl.char_pos = p
	print("STAND %s at %s walkable=%s free=%s furn=%s near=%s" % [
		tag, str(p), str(main.tl.is_walkable(p)),
		str(main.tl.frames[main.tl.index].is_free(p)),
		str(main.tl.furniture_free(p)), str(main.tl.in_door_near(p))])

func _run() -> void:
	await process_frame
	main = load("res://scenes/main.tscn").instantiate()
	root.add_child(main)
	await _wait(0.8)
	await _set_frame(2)
	print("FRAME ", main.tl.index, " ", main.tl.frames[main.tl.index].id)

	# 陆家 a3：院门 G(6,10) 格心 = (2624+6*32+16, 768+10*32+16) = (2832,1104)
	# 站在门洞里、偏院内一侧 12px（原来这里只有 4px 缝，走不进来）
	_stand(Vector2(2832, 1092), "lu_a3_gate")
	await _wait(1.4)
	await _shot("door_lu_a3.png")

	# 磨坊 a3：账房门 D(7,2) 格心 = (1536+7*32+16, 512+2*32+16) = (1776,592)
	# 站在账房内（门西侧一格格心 = 1744,592），门在身后 —— 证明账房进得去
	_stand(Vector2(1744, 592), "mill_a3_account_in")
	await _wait(1.4)
	await _shot("door_mill_a3.png")

	print("DOOR_SHOT_DONE")
	quit(0)