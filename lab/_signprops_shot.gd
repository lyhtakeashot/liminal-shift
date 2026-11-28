extends SceneTree
## 路标/坝贴图化验收截图（窗口模式，非 headless）
## 跑法：lab\_shot.cmd lab_out_signpropshot.txt --path . -s res://lab/_signprops_shot.gd
const OUT_DIR := "res://lab/_shots"
var main: Node = null

func _initialize() -> void: _run()

func _wait(sec: float) -> void:
	var t0 := Time.get_ticks_usec()
	while Time.get_ticks_usec() - t0 < int(sec * 1000000.0):
		await process_frame

func _shot(fname: String) -> void:
	await RenderingServer.frame_post_draw
	var img := root.get_texture().get_image()
	img.save_png(OUT_DIR + "/" + fname)
	print("SHOT %s %dx%d" % [fname, img.get_width(), img.get_height()])

func _run() -> void:
	await process_frame
	main = load("res://scenes/main.tscn").instantiate()
	root.add_child(main)
	await _wait(0.8)

	# ① a5 起点附近 1 号路标（shape 下标 11 ⇒ sign_d 八角牌），人站牌子西南
	main.tl.char_pos = Vector2(1104, 1800)
	await _wait(0.8)
	await _shot("shot_sign_a5.png")

	# ② a5 石坝（rect 704,96,256,128）
	main.tl.char_pos = Vector2(832, 340)
	await _wait(0.8)
	await _shot("shot_dam_a5.png")

	# ③ 退回 a4：1120 与 1920 两个路标同屏（下标 11/12 ⇒ sign_d / sign_a，证明轮换）
	main.tl.step_time(-1)
	await _wait(0.5)
	main.tl.char_pos = Vector2(1520, 1800)
	await _wait(0.9)
	await _shot("shot_sign_a4.png")

	print("SIGNPROPS_SHOT_DONE")
	quit(0)