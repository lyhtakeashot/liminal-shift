extends SceneTree

## H3 实机取证（**窗口模式**，不能加 --headless）：单行字幕框 + 「▽ 空格 / 点击」提示。
##   cmd /c "\"<godot>\" --path . -s res://lab/_h3_shot.gd > lab\_out_h3shot.txt 2>&1"
## 四张：①进半径的提示 ②按 E 后第一句正在写 ③空格 → 等按键 ④再空格 → 第二句

const OUT_DIR := "res://lab/_shots"
var main: Node = null


func _initialize() -> void:
	_run()


func _wait(sec: float) -> void:
	var t0 := Time.get_ticks_usec()
	while Time.get_ticks_usec() - t0 < int(sec * 1000000.0):
		await process_frame


func _key(code: Key) -> void:
	var ev := InputEventKey.new()
	ev.keycode = code
	ev.physical_keycode = code
	ev.pressed = true
	Input.parse_input_event(ev)
	await process_frame
	var up := InputEventKey.new()
	up.keycode = code
	up.physical_keycode = code
	up.pressed = false
	Input.parse_input_event(up)
	await process_frame


func _shot(fname: String) -> void:
	await RenderingServer.frame_post_draw
	var img := root.get_texture().get_image()
	img.save_png(OUT_DIR + "/" + fname)
	var h: Node = main.hearsay
	print("SHOT %s %dx%d | state=%s line_i=%d open=%s" %
		[fname, img.get_width(), img.get_height(),
		str(h.state_name()), int(h._line_i), str(h.is_open())])


func _run() -> void:
	await process_frame
	main = load("res://scenes/main.tscn").instantiate()
	root.add_child(main)
	await _wait(0.5)

	# 初始帧落在 start_frame(A5)，退回 a2_1951
	while int(main.tl.index) > 1:
		main.tl.step_time(-1)
	main.tl.char_pos = Vector2(2048, 880)
	await _wait(0.6)
	await _shot("h3_1_prompt.png")

	await _key(KEY_E)
	await _wait(0.45)
	await _shot("h3_2_line0.png")

	await _key(KEY_SPACE)
	await _wait(0.35)
	await _shot("h3_3_wait0.png")

	await _key(KEY_SPACE)
	await _wait(0.25)
	await _shot("h3_4_line1.png")

	# 播放中按 E 应当关闭
	await _key(KEY_E)
	await _wait(0.2)
	var h: Node = main.hearsay
	print("AFTER_E state=%s open=%s" % [str(h.state_name()), str(h.is_open())])
	print("H3_SHOT_DONE")
	quit(0)