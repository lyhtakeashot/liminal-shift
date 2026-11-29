extends SceneTree

## 室内视图门禁（2026-11-29，用户口径「进入房子后，外界的内容是要黑掉的」；
## lead 二次更正：不是半透压暗，是「进屋只看见这一栋，其余纯黑」，坐标 1:1 不变）。
##
## 验的是 world_view.gd 的室内遮蔽层 + camera_rig.gd 的 lot 夹取 + main.gd 的「先出门再切帧」：
##   ① O1 屋外：与「关掉遮蔽」的基线**同一张画面**（中心像素差 ≤2），且 interior_house 为空
##      —— 没进屋一格都不许黑；
##   ② O2 屋内：该栋 lot 外 2 格处**纯黑**（3×3 均值亮度 ≤8，纯黑就是 0）；
##   ③ O3 院子（lot 内、屋体外）：不黑（≤2）且 interior_house 为空 —— 院子是室外；
##   ④ O4 屋内：屋体（wings）内的取样点不变暗（≤2）—— 遮罩不许漏进屋里；
##   ⑤ O5 转场：按 1/60 秒步进 step_interior_fade，6~12 帧走完（0.15s ⇒ 9 帧）；
##   ⑥ O6 相机：室内时镜头中心点落在该栋 lot 内（夹取生效）；
##   ⑦ O7 时间轴：室内调 main._step_time() 后要么仍在室内且坐标一像素不动，
##      要么（该帧这栋房子不存在）已退回外部地图 —— 两条都不能有半截状态；
##   ⑧ O8 磨坊暗龛：必须在 wings 内（在屋外就说明坐标有问题 ⇒ 报告，不改地图数据）。
## 切帧的细分断言（家具集合随帧刷新、兜底用例）在 interior_frame_switch_check.gd。
##
## 基线的取法：把 world_view.interior_alpha 设 0 ⇒ 目标也是 0 ⇒ 遮罩一层都不画。
## 这就是「无遮罩时」的画面，同一机位、同一帧、同一玩家位置，唯一变量是遮罩。
##
## ⚠️ 必须**窗口模式**跑（像素在 headless 下没有）：
##    cmd /c "lab\_shot.cmd lab_x.txt --path . -s res://_mdtest/interior_dark_check.gd"
## ⚠️ 屏幕坐标一律**拍完图之后**再用当时的 cam.position 换算 —— 相机在 await 期间还在滑，
##    先算坐标再拍图会取到错位的像素（2026-11-29 上一版就是这么错的）。

const VIEW := Vector2(1280, 720)
const TILE := 32.0
const HouseShape = preload("res://scripts/house_shape.gd")

## mill_a3（A3 1976 的磨坊，暗龛在这里）：pos 来自 data/frames.json 的 A3 house 形状。
const MILL_POS := Vector2(1536, 512)
## 屋内：row 9 / col 7，大间室内空地（wings 行 0..10 全是墙内）。
const P_INSIDE_PLAYER := Vector2(1790, 800)
## 院子：lot 行 0..16、屋体只到 row 10 ⇒ row 14 在 lot 内、屋体外。
const P_YARD_PLAYER := Vector2(1790, 1000)
## 屋外：磨坊西南方向的主路一带，离四栋房子都远。
const P_OUTSIDE_PLAYER := Vector2(2400, 1800)

var fails := 0


func _initialize() -> void:
	# autoload 要等脚本编译后注册，先过一帧再 load。
	await process_frame
	var scene: PackedScene = load("res://scenes/main.tscn")
	var inst := scene.instantiate()
	root.add_child(inst)
	for i in 6:
		await process_frame

	var tl = inst.get("tl")
	var cam: Node2D = inst.get_node("CameraRig")
	var world: Control = inst.get_node("CameraRig/WorldView")
	if tl == null or world == null or cam == null:
		# 主场景没组装起来（常见原因：main.gd 有解析错误）—— 直接失败退出，别把窗口挂着。
		print("SCENE_BROKEN tl=%s cam=%s world=%s" % [str(tl), str(cam), str(world)])
		print("INTERIOR_DARK_DONE fails=99")
		quit(0)
		return
	tl.index = 2      # A3 1976，mill_a3 在这一帧
	var cmap: Dictionary = world.get_script().get_script_constant_map()
	print("FADE=%.2fs FEATHER=%.1f STEPS=%d ALPHA=%.2f" % [
		float(cmap.get("INTERIOR_FADE_TIME", 0.0)),
		float(cmap.get("INTERIOR_FEATHER", 0.0)),
		int(cmap.get("INTERIOR_STEPS", 0)),
		float(world.get("interior_alpha"))])

	# ── ① 屋外不变黑 ─────────────────────────────────────────────
	await _place(inst, tl, cam, P_OUTSIDE_PLAYER)
	var out_pair := await _pair(inst, world, cam)
	var ctr := Vector2i(int(VIEW.x * 0.5), int(VIEW.y * 0.5))
	var d1 := absf(_lum(out_pair[1], ctr) - _lum(out_pair[0], ctr))
	_ck("O1_OUTSIDE_NO_DARK", d1 <= 2.0 and String(world.get("interior_house")) == "",
		"center_diff=%.1f house=%s" % [d1, str(world.get("interior_house"))])

	# ── ②④ 进屋：屋外纯黑 + 屋内不漏 ─────────────────────────────
	await _place(inst, tl, cam, P_INSIDE_PLAYER)
	var in_pair := await _pair(inst, world, cam)
	var cam_in: Vector2 = cam.position
	var p_out_s := _sp(Vector2(MILL_POS.x - 2.0 * TILE, P_INSIDE_PLAYER.y), cam_in)
	var p_in_s := _sp(Vector2(1650, 700), cam_in)
	var out_a := _patch_lum(in_pair[0], p_out_s, 8)
	var out_b := _patch_lum(in_pair[1], p_out_s, 8)
	_ck("O2_INSIDE_OUTSIDE_BLACK", out_b <= 8.0,
		"veiled=%.1f (base=%.1f drop=%.1f) at=%s house=%s" % [
			out_b, out_a, out_a - out_b, str(p_out_s), str(world.get("interior_house"))])
	_ck("O2b_INTERIOR_IS_MILL", String(world.get("interior_house")) == "mill_a3",
		"house=%s" % str(world.get("interior_house")))
	var in_a := _lum(in_pair[0], p_in_s)
	var in_b := _lum(in_pair[1], p_in_s)
	_ck("O4_INSIDE_NOT_DARK", absf(in_a - in_b) <= 2.0,
		"inside_diff=%.1f (base=%.1f veiled=%.1f) at=%s" % [
			absf(in_a - in_b), in_a, in_b, str(p_in_s)])

	# ── ⑥ 相机夹在该栋 lot 内 ─────────────────────────────────────
	var lot: Rect2 = world.call("interior_lot_rect")
	var cam_mid := cam_in * -1.0 + VIEW * 0.5   # position = -offset ⇒ offset = -position
	var cam_ok := lot.has_point(cam_mid)
	_ck("O6_CAM_IN_LOT", cam_ok,
		"cam_mid=%s lot=%s" % [str(cam_mid), str(lot)])

	# ── ③ 院子不变黑 ─────────────────────────────────────────────
	await _place(inst, tl, cam, P_YARD_PLAYER)
	var yd_pair := await _pair(inst, world, cam)
	var p_yd_s := _sp(Vector2(P_YARD_PLAYER.x, MILL_POS.y + 14.0 * TILE), cam.position)
	var yd_a := _patch_lum(yd_pair[0], p_yd_s, 8)
	var yd_b := _patch_lum(yd_pair[1], p_yd_s, 8)
	_ck("O3_YARD_NO_DARK", absf(yd_a - yd_b) <= 2.0 and String(world.get("interior_house")) == "",
		"diff=%.1f (base=%.1f veiled=%.1f) at=%s house=%s" % [
			absf(yd_a - yd_b), yd_a, yd_b, str(p_yd_s), str(world.get("interior_house"))])

	# ── ⑦ 室内推时间轴：留在室内、坐标不动（细则见 interior_frame_switch_check）──
	await _place(inst, tl, cam, P_INSIDE_PLAYER)
	var keep_pos: Vector2 = tl.char_pos
	var was_inside := bool(world.call("is_interior"))
	inst.call("_step_time", 1)
	for i in 4:
		await process_frame
	var moved: float = (tl.char_pos as Vector2).distance_to(keep_pos)
	var now_inside := bool(world.call("is_interior"))
	# 坐标一像素不动是硬要求（同一年、同一栋、同一个位置）；
	# 「mill_a3 在 F3 这帧不存在」⇒ 条件不成立 ⇒ 自然回外部视图，不是一条特殊分支。
	_ck("O7_STEP_TIME_KEEPS_POS", moved == 0.0,
		"was_inside=%s after=%s moved=%.4f house=%s frame=%s" % [
			str(was_inside), str(now_inside), moved,
			str(world.get("interior_house")), str(world.get("frame").id)])
	tl.index = 2
	inst.call("_refresh_all")

	# ── ⑤ 转场帧数（纯逻辑步进，不受真实帧率影响）────────────────
	var wv = load("res://scripts/world_view.gd").new()
	wv.set("interior_alpha", 1.0)
	wv.set("_iv_alpha", 0.0)
	wv.set("_iv_from", 0.0)
	wv.set("_iv_target", 1.0)
	wv.set("_iv_t", 0.0)
	wv.set("_iv_fading", true)
	var n := 0
	while n < 600 and not is_equal_approx(float(wv.get("_iv_alpha")), 1.0):
		wv.call("step_interior_fade", 1.0 / 60.0)
		n += 1
	var curtain_peak := 0.0
	# 黑幕必须在转场中途到过 1（否则相机「居中」的瞬移会露出来）
	wv.set("_iv_alpha", 0.0)
	wv.set("_iv_from", 0.0)
	wv.set("_iv_target", 1.0)
	wv.set("_iv_t", 0.0)
	wv.set("_iv_fading", true)
	for i in n:
		wv.call("step_interior_fade", 1.0 / 60.0)
		curtain_peak = maxf(curtain_peak, float(wv.get("_iv_curtain")))
	_ck("O5_FADE_FRAMES", n >= 6 and n <= 12, "frames=%d (60fps 期望 6~12)" % n)
	_ck("O5b_CURTAIN_PEAK", curtain_peak > 0.9, "curtain_peak=%.2f" % curtain_peak)
	wv.free()

	# ── ⑧ 磨坊暗龛（只报告 + 断言，不改地图数据）──────────────────
	_report_niche()

	print("INTERIOR_DARK_DONE fails=%d" % fails)
	quit(0)


## 换站位：写 char_pos → _refresh_all → 等几帧让状态收敛 → **手动把镜头摆到引擎会给的位置
## 并冻住**。为什么冻住：对照图要同一机位，镜头在两张图之间还在 lerp 的话，取到的像素会跨过
## 硬边（2026-11-29 实测 O3 就因为镜头漂移差了 22.7）。
func _place(inst: Node, tl, cam: Node2D, pos: Vector2) -> void:
	tl.char_pos = pos
	inst.call("_refresh_all")
	for i in 6:
		await process_frame
	cam.call("_sync_interior_limit")      # 先让 lot 限制生效（室内 ⇒ 夹在该栋 lot 内）
	var want: Vector2 = cam.call("_edge_ease", pos - VIEW * 0.5)
	cam.set("offset", cam.call("_clamp", want))
	cam.call("_apply")
	cam.set_process(false)                # 冻住：之后不再跟玩家，直到下一次 _place 重摆


## 取一对图：[无遮罩, 有遮罩]。alpha 直接用 step_interior_fade(10.0) 一步到位（t≥1 ⇒ 落定）。
## ⚠️ 改 interior_alpha 之后**必须** refresh_interior()：目标值是在那里算的，
##    漏了这一步目标还是上一次的 1.0，基线图会带着满遮罩拍（第一版就是这么错的）。
func _pair(inst: Node, world: Control, cam: Node2D) -> Array:
	world.set("interior_alpha", 0.0)
	world.call("refresh_interior")
	world.call("step_interior_fade", 10.0)
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	var a := root.get_viewport().get_texture().get_image()
	world.set("interior_alpha", 1.0)
	world.call("refresh_interior")
	world.call("step_interior_fade", 10.0)
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	var b := root.get_viewport().get_texture().get_image()
	return [a, b]


## 世界坐标 → 视口像素（CameraRig 用 position = -offset.floor() 做像素对齐）。
func _sp(world_pt: Vector2, cam_pos: Vector2) -> Vector2i:
	var p := world_pt + cam_pos
	return Vector2i(roundi(p.x), roundi(p.y))


func _lum(img: Image, at: Vector2i) -> float:
	if at.x < 0 or at.y < 0 or at.x >= img.get_width() or at.y >= img.get_height():
		return -1.0
	return img.get_pixel(at.x, at.y).get_luminance() * 255.0


## 3×3（间距 r px）均值：单像素容易正好落在一条暗缝/一个亮点上，取一小片更稳。
func _patch_lum(img: Image, at: Vector2i, r: int) -> float:
	var s := 0.0
	var n := 0
	for dy in [-r, 0, r]:
		for dx in [-r, 0, r]:
			var v := _lum(img, at + Vector2i(dx, dy))
			if v < 0.0:
				continue
			s += v
			n += 1
	return s / float(maxi(n, 1))


func _ck(name: String, ok: bool, detail: String) -> void:
	if not ok:
		fails += 1
	print("%s %s  %s" % ["PASS" if ok else "FAIL", name, detail])


func _wings_of(sid: String) -> Array:
	var out: Array = []
	var d: Dictionary = HouseShape.house(sid)
	for w in d.get("wings", []):
		out.append(Rect2(MILL_POS.x + float(w[0]) * TILE, MILL_POS.y + float(w[1]) * TILE,
			float(w[2]) * TILE, float(w[3]) * TILE))
	return out


func _report_niche() -> void:
	var d: Dictionary = HouseShape.house("mill_a3")
	if d.is_empty():
		print("NICHE house=mill_a3 MISSING")
		_ck("O8_NICHE_INDOOR", false, "house=mill_a3 missing")
		return
	var wings := _wings_of("mill_a3")
	# 2026-11-29 修 O8（原来一直是红的，而且这串门禁要开窗口才跑、不在 headless 批量里，
	# 红点一直没人看见）：改读**原始数据** d["furniture"]，不走 furniture_rects()。
	# 两个原因：① 数据里这件叫「墙基暗龛」（short 才是「暗龛」），精确名对不上；
	# ② 它带 hidden_until="mill::账桌"，开局没收集证物时 furniture_rects() 会整件滤掉
	#    ——「不画/不挡路」是设计，但 O8 验的是**坐标在不在屋体里**，跟可见性无关。
	# 断言口径不变：暗龛矩形必须被某个 wings 矩形 encloses。
	for f in d.get("furniture", []):
		var fd: Dictionary = f
		var nm := "%s|%s" % [String(fd.get("name", "")), String(fd.get("short", ""))]
		if not nm.contains("暗龛"):
			continue
		var r0: Array = fd.get("rect", [0, 0, 1, 1])
		var r := Rect2(MILL_POS.x + float(r0[0]) * TILE, MILL_POS.y + float(r0[1]) * TILE,
			float(r0[2]) * TILE, float(r0[3]) * TILE)
		var inside := false
		for wr in wings:
			if (wr as Rect2).encloses(r):
				inside = true
		print("NICHE name=%s short=%s hidden_until=%s rect=%s wings[0]=%s" % [
			String(fd.get("name", "")), String(fd.get("short", "")),
			String(fd.get("hidden_until", "")), str(r), str(wings[0] as Rect2)])
		_ck("O8_NICHE_INDOOR", inside,
			"%s%s屋体（数据坐标，不看见性）" % [String(fd.get("name", "")),
			"在" if inside else "不在（坐标有问题！报告，不改地图数据）"])
		return
	print("NICHE mill_a3 里没找到「暗龛」家具")
	_ck("O8_NICHE_INDOOR", false, "mill_a3 没有「暗龛」家具")