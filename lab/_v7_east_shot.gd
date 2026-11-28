extends SceneTree

## v7 东街院子截图（G5）。
## 渲染在窗口模式下跑（不能 --headless，否则没有 framebuffer）：
##   cmd /c lab\_run_win.cmd lab\_out_v7shot.txt -s res://lab/_v7_east_shot.gd
## 三张：
##   v7_east_a1.png   1926 年东街（镜头站在院门前的街上）
##   v7_east_a5.png   2026 年东街（同机位，看年代着色差）
##   v7_east_all.png  三院全景（给 6× 特写裁切用）
## 6× 特写由 lab/_v7_zoom.py 从 v7_east_all.png 用 NEAREST 放大裁切，
## 不重新渲染——世界是 1:1 像素绘制的，放大窗口只会看到更大范围，不是变焦。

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
	print("SHOT %s %dx%d" % [fname, img.get_width(), img.get_height()])


func _go(idx: int) -> void:
	while int(main.tl.index) > idx:
		main.tl.step_time(-1)
	while int(main.tl.index) < idx:
		main.tl.step_time(1)
	await _wait(0.35)


func _run() -> void:
	await process_frame
	main = load("res://scenes/main.tscn").instantiate()
	root.add_child(main)
	await _wait(0.6)

	# a1 1926：站在一号院门前的街上
	await _go(0)
	main.tl.char_pos = Vector2(3536, 1536)
	await _wait(0.9)
	await _shot("v7_east_a1.png")

	# a5 2026：同机位
	await _go(4)
	main.tl.char_pos = Vector2(3536, 1536)
	await _wait(0.9)
	await _shot("v7_east_a5.png")

	# 三院全景：镜头拉到中间，把 x3392..4384 整条装进去
	main.tl.char_pos = Vector2(3904, 1536)
	await _wait(0.9)
	await _shot("v7_east_all.png")

	quit()