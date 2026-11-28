extends SceneTree

## 断崖实机截图：南环 / 西环 / 东环三处，验岩面变体与崖顶草沿。
##   cmd /c "\"<godot>\" --path . -s res://lab/_cliff_shot.gd > lab\_out_cliffshot.txt 2>&1"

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
	var img := root.get_texture().get_image()
	img.save_png(OUT_DIR + "/" + fname)
	print("SHOT " + fname)


func _run() -> void:
	await process_frame
	main = load("res://scenes/main.tscn").instantiate()
	root.add_child(main)
	await _wait(0.5)

	# a1_1926（index 0）
	while int(main.tl.index) > 0:
		main.tl.step_time(-1)
	await _wait(0.3)

	# 南侧山体内沿：gy92 起是崖带，人站在 gy88 的田里往南看
	main.tl.char_pos = Vector2(2400, 2752)
	await _wait(0.6)
	await _shot("cliff_south.png")

	# 西侧山体内沿：gx12 是第一个可站格
	main.tl.char_pos = Vector2(448, 1600)
	await _wait(0.6)
	await _shot("cliff_west.png")

	# 东北山体：gy36..38 一带的崖带
	main.tl.char_pos = Vector2(4160, 1120)
	await _wait(0.6)
	await _shot("cliff_ne.png")
	quit()

