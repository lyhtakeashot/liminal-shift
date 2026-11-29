extends SceneTree

## 底部字幕带「不许挡住玩家」检查 —— 任务书 docs/PROMPT-camera-band-exec.md §5 C1/C2/C3。
##
## 跑法（工作目录 = 项目根，Godot 4.7）：
##   headless（只跑 C1/C2，秒级，无截图）：
##     godot --headless --path . -s res://_mdtest/camera_band_check.gd
##   开窗口（同一次跑完 C1/C2，再产出 C3 的 5 张截图到 lab/_shots/）：
##     godot --path . -s res://_mdtest/camera_band_check.gd
##
## 断言口径：
##   · 字幕框上沿不用手写常量，而是把 frames.json 里**全部** hotspot 文本按
##     hud.gd:_draw_hotspot 的排版逐字重算一遍，取最坏（最靠上）的那个上沿；
##     相机常量必须比它还保守 —— 哪天文案变长，C1_BAND_CONST 直接红。
##   · 玩家身体下沿 = 角色中心 y + RADIUS(14)（player.gd 的精灵一帧 32×64，
##     脚底对齐 position.y + 14）；上沿 = y - 50。身体任何一个像素都不许进
##     [上沿, 720) 这条带子 ⇒ 只约束下沿即可。
##   · 相机是插值跟随的（FOLLOW=9），所以不能只验「解析上的落点」，还要把
##     rig._process(1/60) 真跑 300 帧，从最坏起点收敛后再断言。

const Timeline = preload("res://scripts/timeline.gd")
const CameraRig = preload("res://scripts/camera_rig.gd")
const AssetDraw = preload("res://scripts/asset_draw.gd")
const FrameData = preload("res://scripts/frame_data.gd")

const VIEW := Vector2(1280.0, 720.0)
const UI := 2.0
## 世界边界采样内缩量 = **碰撞半宽**，从 frame_data.gd 直读（2026-11-29：14 → 11，
## 身体 28×28 → 22×22）。注意它和下面的 FOOT 不是一回事：FOOT 是精灵脚底偏移，
## 仍然等于 player.gd 的 RADIUS(14)，那边一行没动，所以这里也不能跟着改 FOOT。
var RADIUS := FrameData.CHAR_RADIUS
const FOOT := 14.0        # 脚底 = 角色中心 y + 14（player.gd RADIUS，绘制锚点）
const SHOT_DIR := "res://lab/_shots"

var fails := 0
var checks := 0


func _initialize() -> void:
	_run()


func _ck(name: String, ok: bool, detail := "") -> void:
	checks += 1
	if not ok:
		fails += 1
	print("%s %s%s" % ["PASS" if ok else "FAIL", name, ("  " + detail) if detail != "" else ""])


func _run() -> void:
	var tl := Timeline.new()
	if not tl.load_frames():
		print("FAIL load_frames")
		quit(1)
		return
	var ws := tl.world_size
	var max_off := (ws - VIEW).max(Vector2.ZERO)
	print("WORLD=%.0fx%.0f VIEW=%.0fx%.0f MAX_OFF=%.0f,%.0f" % [ws.x, ws.y, VIEW.x, VIEW.y, max_off.x, max_off.y])
	print("CAMERA_BAND_TOP=%.0f CAMERA_SAFE_BOTTOM=%.0f FOOT_OFFSET=+%.0f" % [CameraRig.BAND_TOP, CameraRig.SAFE_BOTTOM, FOOT])

	# ── 1. 字幕带几何：按 hud.gd 的排版重算，取最坏上沿 ─────────────────
	var band := _band_geometry(tl)
	var band_top: float = band["top"]
	print("BAND_TOP_MEASURED=%.0f  (最坏 %d 行, %s)" % [band_top, int(band["lines"]), String(band["where"])])
	print("BAND_LINES_HIST=%s" % str(band["hist"]))
	_ck("C1_BAND_CONST_NOT_OPTIMISTIC", CameraRig.SAFE_BOTTOM <= band_top - 4.0,
		"SAFE_BOTTOM=%.0f 必须 <= 上沿-4=%.0f" % [CameraRig.SAFE_BOTTOM, band_top - 4.0])
	_ck("C1_BAND_CONST_MATCHES", is_equal_approx(CameraRig.BAND_TOP, band_top),
		"常量 %.0f vs 实测 %.0f（文案变了要同步常量）" % [CameraRig.BAND_TOP, band_top])

	# ── 2. C1：逐帧最南可站行 + 相机插值真跑收敛 ────────────────────────
	var limit := CameraRig.SAFE_BOTTOM
	for fi in tl.frames.size():
		var f: Variant = tl.frames[fi]
		var row := _south_row(f, ws)
		var p := Vector2(float(row["x0"]), float(row["y"]))
		var rig := CameraRig.new()
		rig.setup_viewport(ws)
		rig.set_target(p)
		rig.offset = Vector2(-25.0, -25.0)   # 从最坏起点收敛（好让断言不只依赖初值）
		for i in 300:
			rig._process(1.0 / 60.0)
		var oy: float = rig.offset.y
		var sb: float = p.y + FOOT - floor(oy)
		var reveal := maxf(0.0, oy - max_off.y)
		print("FRAME[%d] %s south_row_y=%.0f free_x=%.0f..%.0f n=%d settled_offset=%.0f,%.0f screen_bottom=%.0f limit=%.0f reveal_px=%.0f" % [
			fi, String(f.id), float(row["y"]), float(row["x0"]), float(row["x1"]), int(row["n"]),
			rig.offset.x, oy, sb, limit, reveal])
		_ck("C1_SOUTH_%s" % String(f.id), sb <= limit,
			"脚底屏幕 y=%.0f 必须 <= %.0f（差 %+.0f）" % [sb, limit, limit - sb])
		# 同一行最东的可站点也要过（东西两极 + 南沿的组合）
		var pe := Vector2(float(row["x1"]), float(row["y"]))
		rig.set_target(pe)
		rig.offset = Vector2(ws.x, 0.0)
		for i in 300:
			rig._process(1.0 / 60.0)
		var sbe: float = pe.y + FOOT - floor(rig.offset.y)
		_ck("C1_SOUTH_E_%s" % String(f.id), sbe <= limit, "脚底=%.0f <= %.0f" % [sbe, limit])
		# 反方向收敛（从南沿一路往北收）：不能靠 lerp 的方向性蒙过去
		rig.set_target(Vector2(float(row["x0"]), float(row["y"])))
		rig.offset = Vector2(0.0, ws.y)
		for i in 300:
			rig._process(1.0 / 60.0)
		_ck("C1_CONVERGE_%s" % String(f.id), is_equal_approx(rig.offset.y, oy),
			"从南向北收敛 %.3f vs 从北向南 %.3f" % [rig.offset.y, oy])
		rig.free()

	# ── 3. C1：全网格可站点（含所有帧）+ 递归下界的解析断言 ───────────────
	var probe := CameraRig.new()
	probe.setup_viewport(ws)
	var checked := 0
	var worst := -1.0e9
	var bad: Array = []
	var min_off_y := 1.0e9
	var min_off_x := 1.0e9
	for fi in tl.frames.size():
		var f: Variant = tl.frames[fi]
		var y := 240.0
		while y <= ws.y - RADIUS:
			var x := 40.0
			while x <= ws.x - 40.0:
				var p := Vector2(x, y)
				if f.is_free(p):
					checked += 1
					probe.set_target(p)
					probe.offset = Vector2.ZERO
					probe._clamp_offset()
					var sb: float = p.y + FOOT - floor(probe.offset.y)
					worst = maxf(worst, sb)
					min_off_x = minf(min_off_x, probe.offset.x)
					min_off_y = minf(min_off_y, probe.offset.y)
					if sb > limit + 0.001 and bad.size() < 8:
						bad.append("(%s %.0f,%.0f -> %.0f)" % [String(f.id), x, y, sb])
				x += 32.0
			y += 32.0
	print("GRID_STANDABLE=%d worst_screen_bottom=%.0f min_offset=%.0f,%.0f" % [checked, worst, min_off_x, min_off_y])
	_ck("C1_ALL_STANDABLE", bad.is_empty(), "越界样本=%s" % str(bad))
	_ck("C2_NO_NEGATIVE_OFFSET", min_off_x >= 0.0 and min_off_y >= 0.0,
		"min_offset=%.0f,%.0f" % [min_off_x, min_off_y])

	# ── 4. C2：北/西/东/中央行为不变（与 legacy 夹取逐点等值）────────────
	var probes := [
		{"n": "NORTH", "p": Vector2(ws.x * 0.5, RADIUS)},
		{"n": "WEST", "p": Vector2(RADIUS, ws.y * 0.5)},
		{"n": "EAST", "p": Vector2(ws.x - RADIUS, ws.y * 0.5)},
		{"n": "CENTER", "p": ws * 0.5},
		{"n": "SOUTH_MID", "p": Vector2(ws.x * 0.5, ws.y - RADIUS)},
		{"n": "NORTH_EDGE_SECOND", "p": Vector2(ws.x - RADIUS, RADIUS)},
	]
	for pr: Dictionary in probes:
		var p: Vector2 = pr["p"]
		var legacy: Vector2 = (p - VIEW * 0.5).clamp(Vector2.ZERO, max_off)
		var min_y: float = ceilf(p.y + FOOT - limit)
		var rig := CameraRig.new()
		rig.setup_viewport(ws)
		rig.set_target(p)
		rig.offset = Vector2.ZERO
		for i in 300:
			rig._process(1.0 / 60.0)
		var inactive := legacy.y >= min_y
		print("C2 %-16s p=%.0f,%.0f legacy=%.0f,%.0f settled=%.0f,%.0f min_y=%.0f constraint_active=%s" % [
			String(pr["n"]), p.x, p.y, legacy.x, legacy.y, rig.offset.x, rig.offset.y, min_y, str(not inactive)])
		_ck("C2_%s_IN_RANGE" % String(pr["n"]),
			rig.offset.x >= 0.0 and rig.offset.x <= max_off.x + 0.001 and rig.offset.y >= 0.0,
			"offset=%.0f,%.0f" % [rig.offset.x, rig.offset.y])
		_ck("C2_%s_LEGACY_EQ" % String(pr["n"]), (not inactive) or rig.offset.is_equal_approx(legacy),
			"constraint 不生效时必须与旧夹取完全一致：legacy=%.1f,%.1f settled=%.1f,%.1f" % [legacy.x, legacy.y, rig.offset.x, rig.offset.y])
		rig.free()

	# 全图 128px 网格：约束不生效处必须与 legacy 逐点等值（行为不变的规模证据）
	var probe2 := CameraRig.new()
	probe2.setup_viewport(ws)
	var same := 0
	var active := 0
	var drift := 0
	var y2 := 8.0
	while y2 <= ws.y - 8.0:
		var x2 := 8.0
		while x2 <= ws.x - 8.0:
			var p := Vector2(x2, y2)
			var legacy: Vector2 = (p - VIEW * 0.5).clamp(Vector2.ZERO, max_off)
			probe2.set_target(p)
			# 从 legacy 的落点出发过一遍 shipped 的夹取（不是从 0 出发，那样测的是
			# 「下界」而不是「跟旧行为的差」）
			probe2.offset = p - VIEW * 0.5
			probe2._clamp_offset()
			var min_y: float = ceilf(p.y + FOOT - limit)
			if legacy.y >= min_y:
				if probe2.offset.is_equal_approx(legacy):
					same += 1
				else:
					drift += 1
			else:
				active += 1
			x2 += 128.0
		y2 += 128.0
	print("C2_SWEEP legacy_eq=%d constraint_active=%d drift=%d" % [same, active, drift])
	_ck("C2_SWEEP_NO_DRIFT", drift == 0 and same > 500, "same=%d active=%d drift=%d" % [same, active, drift])

	# ── 5. C3：窗口模式才跑截图（headless 拿不到画面）──────────────────
	if DisplayServer.get_name() == "headless":
		print("SKIP C3_SHOTS (headless: 去掉 --headless 再跑一次才产截图)")
	else:
		await _shots(tl, ws)

	print("RESULT checks=%d FAILS=%d" % [checks, fails])
	quit(0 if fails == 0 else 1)


# ────────────────────────────── 字幕带几何 ──────────────────────────────

## 逐字复刻 hud.gd:_draw_hotspot 的排版：
##   w = size.x - 40*UI; 折行宽 = w - pad*2 (pad = 8*UI)
##   h = pad*2 + line_h + 行数*line_h (line_h = 13*UI)
##   y = size.y - 34*UI - h
func _band_geometry(tl) -> Dictionary:
	var font: Font = ThemeDB.fallback_font
	var fs := int(10.0 * UI)
	var wrap_w := VIEW.x - 40.0 * UI - 2.0 * 8.0 * UI
	var best_top := VIEW.y
	var best_lines := 0
	var where := ""
	var hist := {}
	for fi in tl.frames.size():
		var f: Variant = tl.frames[fi]
		for h in f.hotspots:
			var d: Dictionary = h
			var text := String(d.get("text", ""))
			if text == "":
				continue
			var lines := _wrap_count(font, text, wrap_w, fs)
			hist[lines] = int(hist.get(lines, 0)) + 1
			var top := VIEW.y - 34.0 * UI - (2.0 * 8.0 * UI + 13.0 * UI + float(lines) * 13.0 * UI)
			if top < best_top:
				best_top = top
				best_lines = lines
				where = "%s / %s" % [String(f.id), String(d.get("title", ""))]
	return {"top": best_top, "lines": best_lines, "where": where, "hist": hist}


## hud.gd:_wrap 的行数版（同一个判据：累积到超宽就切）。
func _wrap_count(font: Font, text: String, max_w: float, fs: int) -> int:
	var n := 1
	var cur := ""
	for i in text.length():
		var ch := text[i]
		var test := cur + ch
		if cur != "" and font.get_string_size(test, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x > max_w:
			n += 1
			cur = ch
		else:
			cur = test
	return n


# ────────────────────────────── 最南可站行 ──────────────────────────────

## 同 greybox_check 的遍历口径（is_free + 世界边界 r..ws-r），但 y 逐像素逼近，
## 拿到「真正最南」那一行以及该行可站的 x 范围（东西两极）。
func _south_row(f, ws: Vector2) -> Dictionary:
	var y := ws.y - RADIUS
	var guard := 0
	while y >= RADIUS and guard < 400:
		guard += 1
		var x0 := -1.0
		var x1 := -1.0
		var n := 0
		var x := RADIUS
		while x <= ws.x - RADIUS:
			if f.is_free(Vector2(x, y)):
				if x0 < 0.0:
					x0 = x
				x1 = x
				n += 1
			x += 1.0
		if n > 0:
			return {"y": y, "x0": x0, "x1": x1, "n": n}
		y -= 1.0
	return {"y": 0.0, "x0": 0.0, "x1": 0.0, "n": 0}


# ────────────────────────────── C3 截图 ──────────────────────────────

func _shots(tl, ws: Vector2) -> void:
	DisplayServer.window_set_size(Vector2i(int(VIEW.x), int(VIEW.y)))
	var main: Node = load("res://scenes/main.tscn").instantiate()
	root.add_child(main)
	await process_frame
	await _wait(0.6)

	for fi in tl.frames.size():
		# 帧对齐：tl.index 初始在 A5，step_time 退/进到目标帧
		var guard := 0
		while main.tl.index > fi and guard < 12:
			guard += 1
			main.tl.step_time(-1)
		guard = 0
		while main.tl.index < fi and guard < 12:
			guard += 1
			main.tl.step_time(1)
		var f: Variant = tl.frames[fi]
		var row := _south_row(f, ws)
		var p := Vector2(floorf((float(row["x0"]) + float(row["x1"])) * 0.5), float(row["y"]))
		if not f.is_free(p):
			p = Vector2(float(row["x0"]), float(row["y"]))
		main.tl.char_pos = p
		await _wait(1.4)   # 让镜头插值收敛（FOLLOW=9）
		await _shot_and_check(main, f, p, fi)
	main.queue_free()
	await process_frame


func _wait(sec: float) -> void:
	var t := Time.get_ticks_usec() + int(sec * 1000000.0)
	while Time.get_ticks_usec() < t:
		await process_frame


func _shot_and_check(main: Node, f, p: Vector2, fi: int) -> void:
	await RenderingServer.frame_post_draw
	var img := root.get_texture().get_image()
	var name := "band_south_%s" % String(f.id)
	var path := "%s/%s.png" % [SHOT_DIR, name]
	var err := img.save_png(path)
	_ck("C3_SAVE_%s" % String(f.id), err == OK, "%s (%dx%d)" % [path, img.get_width(), img.get_height()])
	if err != OK:
		return
	_ck("C3_VIEWPORT_%s" % String(f.id), img.get_width() == int(VIEW.x) and img.get_height() == int(VIEW.y),
		"画面必须正好 %dx%d，否则字幕带常量不适用" % [int(VIEW.x), int(VIEW.y)])

	var rig: Node = main.camera_rig
	var off: Vector2 = rig.offset
	var fx := floorf(off.x)
	var fy := floorf(off.y)
	var pal := _palette(String(f.id))
	# 玩家身体框（屏幕坐标）
	var px := p.x - fx
	var body_bottom := p.y + FOOT - fy
	var body_top := body_bottom - 64.0
	print("SHOT %s player_screen=(%.0f,%.0f) body=%.0f..%.0f offset=%.0f,%.0f" % [
		name, px, body_bottom, body_top, body_bottom, off.x, off.y])
	_ck("C3_%s_BODY_ABOVE_BAND" % String(f.id), body_bottom <= CameraRig.SAFE_BOTTOM,
		"身体下沿=%.0f <= %.0f" % [body_bottom, CameraRig.SAFE_BOTTOM])

	# 5.1 露边不许是黑/清屏色：世界下沿以下全部采样点亮度 >= 0.10
	var seam := ws_world_h(main) - fy   # 世界矩形下沿落在屏幕哪一行
	var clear_col: Color = ProjectSettings.get_setting("rendering/environment/defaults/default_clear_color")
	var dark := 0
	var dark_worst := 1.0
	var samples := 0
	var y := int(seam) + 2
	while y < int(VIEW.y):
		var x := 8
		while x < int(VIEW.x):
			if absf(float(x) - px) < 56.0:   # 玩家/自己影子的竖条，单独查（见 5.5）
				x += 40
				continue
			var c := img.get_pixel(x, y)
			var lum := c.get_luminance()
			samples += 1
			dark_worst = minf(dark_worst, lum)
			if lum < 0.10:
				dark += 1
			x += 40
		y += 6
	print("SHOT %s seam_y=%.0f strip_samples=%d darkest_luma=%.3f clear=%s" % [
		name, seam, samples, dark_worst, str(clear_col)])
	_ck("C3_%s_NO_BLACK_EDGE" % String(f.id), dark == 0,
		"露边区亮度 <0.10 的采样点=%d/%d（清屏色 %s）" % [dark, samples, str(clear_col)])

	# 5.2 露边必须续的是「地图底色 + 地面瓦片」：与瓦片色板逐个比对
	var far := 0
	var far_worst := 0.0
	var pal_n := 0
	var y2 := int(seam) + 2
	while y2 < 658:      # 658 之后是底部时间轴条（半透明覆盖，单独看亮度）
		var x2 := 8
		while x2 < int(VIEW.x):
			if absf(float(x2) - px) < 56.0:
				x2 += 40
				continue
			var c := img.get_pixel(x2, y2)
			var d := 9.0
			for q in pal:
				d = minf(d, absf(q.r - c.r) + absf(q.g - c.g) + absf(q.b - c.b))
			pal_n += 1
			far_worst = maxf(far_worst, d)
			if d > 0.12:
				far += 1
			x2 += 40
		y2 += 6
	print("SHOT %s palette_samples=%d off_palette=%d worst_dist=%.3f" % [name, pal_n, far, far_worst])
	_ck("C3_%s_BACKDROP_IS_GROUND" % String(f.id), pal_n > 0 and far * 100 <= pal_n * 5,
		"离色板 >0.12 的采样点=%d/%d (worst=%.3f)" % [far, pal_n, far_worst])

	# 5.3 接缝：同相位 32px 平铺 ⇒ 世界内那一行与越过接缝 32px 的那一行应几乎全等
	var dsum := 0.0
	var dmax := 0.0
	var dn := 0
	var sx := 4
	while sx < int(VIEW.x) - 4:
		var a := img.get_pixel(sx, int(seam) - 2)
		var b := img.get_pixel(sx, int(seam) + 30)
		var dd := absf(a.r - b.r) + absf(a.g - b.g) + absf(a.b - b.b)
		dsum += dd
		dmax = maxf(dmax, dd)
		dn += 1
		sx += 4
	print("SHOT %s seam_phase_diff mean=%.4f max=%.4f" % [name, dsum / maxf(1.0, float(dn)), dmax])
	_ck("C3_%s_SEAM_INVISIBLE" % String(f.id), dsum / maxf(1.0, float(dn)) < 0.02,
		"接缝均值差=%.4f (<0.02 视为看不出)" % [dsum / maxf(1.0, float(dn))])

	# 5.4 玩家真的画出来了（身体框里明显异于地面的像素够多）+ 脚下是地不是黑
	var ink := 0
	var bx := int(px) - 16
	var by := int(body_top)
	while by < int(body_bottom):
		var x3 := bx
		while x3 < bx + 32:
			if x3 >= 0 and x3 < int(VIEW.x) and by >= 0 and by < int(VIEW.y):
				var c := img.get_pixel(x3, by)
				var d := 9.0
				for q in pal:
					d = minf(d, absf(q.r - c.r) + absf(q.g - c.g) + absf(q.b - c.b))
				if d > 0.15:
					ink += 1
			x3 += 1
		by += 1
	print("SHOT %s player_ink=%d/2048 px=%.0f" % [name, ink, px])
	_ck("C3_%s_PLAYER_DRAWN" % String(f.id), ink > 200, "身体框内非地面像素=%d/2048" % ink)

	# 5.5 脚在地面：脚正下方那一小块有玩家自己的影子（player.gd:103 画的
	#     draw_circle(base+(0,9.8), 12.6, 黑 alpha)），所以「脚下」不能拿色板硬比；
	#     判两件事：① 影子区不许是露边的黑（亮度够）；② 脚两侧 20~44px 的同一批行
	#     必须仍是地面瓦片色 —— 这才是「地面一直续到脚下」的证据。
	var foot_lum := 1.0
	var fy2 := int(body_bottom) + 1
	while fy2 < int(body_bottom) + 23:
		var x4 := int(px) - 14
		while x4 <= int(px) + 14:
			if x4 >= 0 and x4 < int(VIEW.x) and fy2 >= 0 and fy2 < int(VIEW.y):
				foot_lum = minf(foot_lum, img.get_pixel(x4, fy2).get_luminance())
			x4 += 1
		fy2 += 1
	_ck("C3_%s_UNDER_FEET_NOT_BLACK" % String(f.id), foot_lum >= 0.10,
		"脚下（含影子）最暗亮度=%.3f（清屏色亮度 0.3，纯黑=0）" % foot_lum)

	var side_ok := true
	var worst_side := 0.0
	var fy3 := int(body_bottom) + 1
	while fy3 < int(body_bottom) + 23:
		for dx: int in [-44, -36, -28, -20, 20, 28, 36, 44]:
			var x5 := int(px) + dx
			if x5 >= 0 and x5 < int(VIEW.x) and fy3 >= 0 and fy3 < int(VIEW.y):
				var c := img.get_pixel(x5, fy3)
				var d := 9.0
				for q in pal:
					d = minf(d, absf(q.r - c.r) + absf(q.g - c.g) + absf(q.b - c.b))
				worst_side = maxf(worst_side, d)
				if d > 0.03:
					side_ok = false
		fy3 += 1
	_ck("C3_%s_FEET_ON_GROUND" % String(f.id), side_ok,
		"脚两侧 20~44px 与地面瓦片色差 worst=%.3f" % worst_side)


func ws_world_h(main: Node) -> float:
	var tl = main.tl
	if tl != null and tl.world_size is Vector2:
		return tl.world_size.y
	return 3600.0


## 该帧地面瓦片里出现的全部颜色（用来判「露边是不是真在续地面」）。
func _palette(frame_id: String) -> Array:
	var out: Array = []
	var tex: Texture2D = AssetDraw.ground_tex(frame_id)
	if tex == null:
		return out
	var img: Image = tex.get_image()
	if img == null:
		return out
	for y in img.get_height():
		for x in img.get_width():
			var c := img.get_pixel(x, y)
			var dup := false
			for o in out:
				if absf(o.r - c.r) + absf(o.g - c.g) + absf(o.b - c.b) < 0.004:
					dup = true
					break
			if not dup:
				out.append(c)
	return out