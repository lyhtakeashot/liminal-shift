extends SceneTree
const OUT_DIR := "res://lab/_shots"
var main: Node = null
func _initialize() -> void: _run()
func _wait(sec: float) -> void:
	var t0 := Time.get_ticks_usec()
	while Time.get_ticks_usec() - t0 < int(sec * 1000000.0):
		await process_frame
func _shot(fname: String) -> void:
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(OUT_DIR + "/" + fname)
	print("SHOT " + fname)
func _go(gx: int, gy: int) -> void:
	main.tl.char_pos = Vector2(gx * 32, gy * 32)
func _run() -> void:
	await process_frame
	main = load("res://scenes/main.tscn").instantiate()
	root.add_child(main)
	await _wait(0.5)
	while int(main.tl.index) < 4: main.tl.step_time(1)
	await _wait(0.3)
	_go(16, 52)
	await _wait(0.5)
	await _shot("edge_west_road.png")
	_go(132, 52)
	await _wait(0.5)
	await _shot("edge_east_off.png")
	_go(70, 93)
	await _wait(0.5)
	await _shot("edge_south_off.png")
	print("EDGE_DONE")
	quit(0)