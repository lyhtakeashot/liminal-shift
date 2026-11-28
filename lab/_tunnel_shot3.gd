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
func _run() -> void:
	await process_frame
	main = load("res://scenes/main.tscn").instantiate()
	root.add_child(main)
	await _wait(0.5)
	while int(main.tl.index) < 4: main.tl.step_time(1)
	await _wait(0.3)
	main.tl.char_pos = Vector2(131 * 32, 52 * 32)
	await _wait(0.5)
	await _shot("tun_east_close.png")
	main.tl.char_pos = Vector2(126 * 32, 52 * 32)
	await _wait(0.5)
	await _shot("tun_east_wide.png")
	while int(main.tl.index) > 0: main.tl.step_time(-1)
	await _wait(0.4)
	main.tl.char_pos = Vector2(131 * 32, 52 * 32)
	await _wait(0.5)
	await _shot("tun_east_a1.png")
	while int(main.tl.index) < 4: main.tl.step_time(1)
	await _wait(0.4)
	main.tl.char_pos = Vector2(13 * 32, 52 * 32)
	await _wait(0.5)
	await _shot("tun_west_close.png")
	main.tl.char_pos = Vector2(18 * 32, 52 * 32)
	await _wait(0.5)
	await _shot("tun_west_wide.png")
	print("TUNNEL_DONE")
	quit(0)