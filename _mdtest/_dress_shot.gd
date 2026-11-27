extends SceneTree

## 装饰草稿 v1 的实机截图（D5 交付）：
##   1) 村口：A5 西口主路，能看到西山·北 + 南街空房 + 路带
##   2) 南半空地：A4 南半（无田瓦那帧），能看到田埂围栏 + 山脚围栏 + 南屏山
## 跑法（必须窗口模式，--headless 拿不到 framebuffer）：
##   godot --path . -s res://_mdtest/_dress_shot.gd

const OUT := "res://lab/_shots"
const Timeline = preload("res://scripts/timeline.gd")


func _init() -> void:
	_run.call_deferred()


func _shot(main, tl, frame_id: String, at: Vector2, facing: Vector2, name: String) -> void:
	var idx := -1
	for i in tl.frames.size():
		if String(tl.frames[i].id) == frame_id:
			idx = i
	if idx < 0:
		print("FAIL frame %s not found" % frame_id)
		return
	tl.index = idx
	tl.axis = 0
	tl.exit_phasing()
	tl.char_pos = at
	main.player.position = at
	main.player.facing = facing
	main._refresh_all()
	# 相机是 lerp 跟随（camera_rig.gd:71-82），两帧追不到位 ⇒ 直接把 offset 摆到目标处
	var rig = main.camera_rig
	rig.set_target(at)
	rig.offset = rig._clamp(at - Vector2(1280, 720) * 0.5)
	rig._clamp_offset()
	rig._apply()
	await process_frame
	await RenderingServer.frame_post_draw
	await process_frame
	await RenderingServer.frame_post_draw
	var img: Image = root.get_texture().get_image()
	var path := "%s/%s.png" % [OUT, name]
	img.save_png(ProjectSettings.globalize_path(path))
	print("SHOT %s frame=%s at=%s walkable=%s world_frame=%s rig_offset=%s" % [
		path, frame_id, str(at), str(tl.is_walkable(at)),
		str(main.world.frame.id if main.world.frame != null else "null"),
		str(rig.offset)])


func _run() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT))
	var main = load("res://scenes/main.tscn").instantiate()
	root.add_child(main)
	await process_frame
	await process_frame

	var tl = main.tl
	if tl == null:
		print("FAIL: main.tl is null")
		quit(1)
		return

	# 1) 台地坡道口：A4 站在西南台地坡道缺口北侧（缺口 gx9..12 / gy90..91），朝南看崖带断口
	await _shot(main, tl, "a4_2001", Vector2(352, 2864), Vector2.DOWN, "dress_shot_plateau")
	# 2) 站顶面：A1 站在西南台地顶面（不画任何东西，只有底下的地面），朝东看崖带
	await _shot(main, tl, "a1_1926", Vector2(880, 3200), Vector2.RIGHT, "dress_shot_plateau_top")
	# 3) 院子排：A5 主路上朝北看三座院子 + 空房（北面远处是东北台地的崖带）
	await _shot(main, tl, "a5_2026", Vector2(3600, 1500), Vector2.UP, "dress_shot_yard")

	quit(0)