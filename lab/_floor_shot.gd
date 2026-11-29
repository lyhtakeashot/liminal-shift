extends SceneTree

## 房屋地面实机截图（2026-11-29，用户反馈「房屋草皮还是草稿色块」）。
## 两张 1280×720：2026 学校室内（水磨石地板）、2001 沈家室内（水泥地板）。
##
## 屋顶只在玩家进到房子里时才让开（world_view `_draw_roof` 的
## `_player_inside` / `_player_in_roof_apron`），所以 char_pos 必须**站在屋里**，
## 否则拍到的是屋顶而不是室内地面。
##
## ⚠️ 镜头是**跟玩家**的：CameraRig 每帧把镜头拉到 char_pos 上，`set_target`
##    会被覆盖，所以要「看哪儿」就把玩家放到哪儿。

func _initialize() -> void:
	# autoload（Aud 等）要等脚本编译之后才注册；先让一帧过去再 load。
	await process_frame
	var scene: PackedScene = load("res://scenes/main.tscn")
	var inst := scene.instantiate()
	root.add_child(inst)
	for i in 6:
		await process_frame

	var tl = inst.get("tl")
	var cam: Node2D = inst.get_node("CameraRig")

	# {帧序号, 玩家站位（屋里）, 名字}
	# a4 = idx 3（2001 沈家），a5 = idx 4（2026 学校）
	var shots := [
		{"idx": 4, "pos": Vector2(1152, 2048), "name": "floor_school_a5"},
		{"idx": 3, "pos": Vector2(960, 992), "name": "floor_shen_a4"},
	]
	# QA 用（不属于交付件）：FLOOR_SHOT_QA=1 时多拍几张，看其余年代/户型的瓦对不对
	if OS.has_environment("FLOOR_SHOT_QA"):
		shots.append({"idx": 0, "pos": Vector2(480, 512), "name": "qa_shen_a1"})
		shots.append({"idx": 1, "pos": Vector2(480, 512), "name": "qa_shen_a2"})
		shots.append({"idx": 2, "pos": Vector2(480, 512), "name": "qa_shen_a3"})
		shots.append({"idx": 4, "pos": Vector2(2560, 2048), "name": "qa_toyshop_a5"})
	for sh in shots:
		tl.index = int(sh["idx"])
		tl.char_pos = sh["pos"]
		inst.call("_refresh_all")
		cam.call("set_target", sh["pos"])
		for i in 30:
			await process_frame
		print("CAM %s pos=%s actual=%s" % [sh["name"], sh["pos"], cam.global_position])
		var img := root.get_viewport().get_texture().get_image()
		img.save_png("res://lab/_shots/%s.png" % sh["name"])
		print("SHOT %s %dx%d" % [sh["name"], img.get_width(), img.get_height()])
	quit(0)