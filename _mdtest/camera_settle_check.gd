extends SceneTree

## 屋内切帧「落位过渡」门禁 S1–S8（2026-11-29 cam-settle，任务书 docs/PROMPT-cam-settle-exec.md §4）。
##
## 验的是 camera_rig.gd 新增的 settle 状态机：
##   切帧 / 进屋出屋那一帧，offset 先钉在「玩家居中」（不夹取），再用 SETTLE_SEC 缓动到
##   `_clamp(player_centered)`（这一栋整体显现的常规位置）；过渡期间不 `_clamp_offset()`。
##
## 为什么用**真实主场景**而不是裸 CameraRig：
##   ① 相机要读兄弟节点 WorldView 的 is_interior()/interior_lot_rect()/frame.id，
##      裸 rig 没有这些，「自己检测、不让 Main 通知」这条根本验不到；
##   ② S6 的「切帧前后 target_pos 零位移」必须走 main 的真实入口 `_step_time()` 才有意义。
##
## 相机自身的 `_process` 关掉，按固定 1/60 步进：过渡时长只由 SETTLE_SEC 决定，
## 断言不依赖真实帧率 / 墙钟（与 camera_band_check 的「真跑 300 帧」同一哲学）。
##
## 跑法（工作目录 = 项目根）：
##   cmd /c "\"D:\steam\...\godot.windows.opt.tools.64.exe\" --headless --path . -s res://_mdtest/camera_settle_check.gd"
## 末行：CAMERA_SETTLE_DONE fails=<n> checks=<m>
##
## 场景坐标（全部由 data/frames.json + _ref/houses/houses_data.json 实测）：
##   · mill_a2（A2 1951）lot 576×416 @(1536,512) ⇒ 两轴都塞得下 ⇒ 镜头钉死在 lot 中心
##   · mill_a3（A3 1976）lot 576×544 @(1536,512) ⇒ y 方向比 a2 多 128px
##     ⇒ 旧代码切帧那一刻 offset.y 360→424（64px 平移），这正是「主角瞬移」的观感来源
##   · market（A4/A5）lot 1344×896 @(2464,320) ⇒ 比视口大，镜头能真的跟着玩家滑

const VIEW := Vector2(1280, 720)
const DT := 1.0 / 60.0
const CENTER := Vector2(640, 360)

## 磨坊屋内：mill_a2 / mill_a3 的 wings[0] = (0,0,15,11) ⇒ x 1536..2048、y 512..896。
const P_MILL_IN := Vector2(1790, 800)
## 磨坊院子：mill_a3 的 lot 行 0..16（y 512..1056）内，但屋体只到 row 10 ⇒ 屋外、lot 内。
const P_MILL_YARD := Vector2(1790, 1000)
## 户外：离四栋房子都远（interior_dark_check 同款取样点）。
const P_OUT := Vector2(2400, 1800)
## market 屋内（A4/A5）：x 2464..3808、y 320..1216。
const P_MARKET := Vector2(3140, 880)
const P_MARKET_4 := Vector2(3144, 880)   # 过渡中把玩家推移 4px（S4 取消条件）

var fails := 0
var checks := 0
var inst: Node
var tl
var cam: Node2D
var world: Control


func _initialize() -> void:
	# autoload 要等脚本编译后注册，先过一帧再 load（同 interior_dark_check）。
	await process_frame
	var scene: PackedScene = load("res://scenes/main.tscn")
	inst = scene.instantiate()
	root.add_child(inst)
	for i in 6:
		await process_frame

	tl = inst.get("tl")
	cam = inst.get_node("CameraRig")
	world = inst.get_node("CameraRig/WorldView")
	if tl == null or cam == null or world == null:
		print("SCENE_BROKEN tl=%s cam=%s world=%s" % [str(tl), str(cam), str(world)])
		print("CAMERA_SETTLE_DONE fails=99 checks=0")
		quit(0)
		return

	# 相机不再自己跑：下面全部按固定 1/60 手动步进。
	cam.set_process(false)
	var cmap: Dictionary = cam.get_script().get_script_constant_map()
	print("SETTLE_SEC=%.2f FOLLOW=%.1f VIEW=%s WORLD=%s" % [
		float(cmap.get("SETTLE_SEC", -1.0)), float(cmap.get("FOLLOW", -1.0)),
		str(VIEW), str(tl.world_size)])

	_run_s1_s2_s3_s6()
	_run_s7_enter()
	_run_s5_outdoor()
	_run_s4_cancel()
	_run_s8_time_mode()

	print("CAMERA_SETTLE_DONE fails=%d checks=%d" % [fails, checks])
	quit(1 if fails > 0 else 0)


# ────────────────────────────── 场景 S1/S2/S3/S6 ──────────────────────────────

## 屋内切帧 A2 1951 → A3 1976（磨坊，lot 变了）。
func _run_s1_s2_s3_s6() -> void:
	_place(1, P_MILL_IN)
	_step(200)
	var lot_a2: Rect2 = world.call("interior_lot_rect")
	var pre_pos: Vector2 = tl.char_pos
	var pre_off: Vector2 = cam.get("offset")

	# 切帧走 main 的真实入口：室内推时间轴 = 留在室内、坐标一像素不动。
	inst.call("_step_time", 1)
	world.call("refresh_interior")   # 真实游戏里这一步由 WorldView._process 做（晚一帧）
	var post_pos: Vector2 = tl.char_pos
	var lot_a3: Rect2 = world.call("interior_lot_rect")
	var moved := pre_pos.distance_to(post_pos)
	print("S1_LOTS a2=%s a3=%s pre_offset=%s frame=%s" % [
		str(lot_a2), str(lot_a3), str(pre_off), String(world.get("frame").id)])

	var centered: Vector2 = P_MILL_IN - VIEW * 0.5

	# ── S1：切帧后的第一帧，玩家屏幕坐标 = 屏幕正中 ──
	_step(1)
	var off0: Vector2 = cam.get("offset")
	var scr0 := _screen_of(P_MILL_IN)
	_ck("S1", absf(scr0.x - CENTER.x) <= 1.5 and absf(scr0.y - CENTER.y) <= 1.5,
		"CUT_FIRST_FRAME player_screen=%s offset=%s settle_t=%.3f" % [
			str(scr0), str(off0), float(cam.get("settle_t"))])

	# 落定点只能在触发之后再取：触发帧里 _detect_settle 才把新 lot 认下来，
	# 之前 _clamp() 还在用 a2 的旧 lot（会算出 (1184,360)，把 S3 的基准带偏）。
	var settled: Vector2 = cam.call("_clamp", centered)

	# ── S3：过渡期间到落定点的曼哈顿距离单调不增（允许 0.5px 抖动）──
	var prev := _sum_abs(off0 - settled)
	var peak := prev
	var mono := true
	var worst_jump := 0.0
	var seq: Array = [snappedf(prev, 0.01)]
	for _i in 32:
		_step(1)
		var o: Vector2 = cam.get("offset")
		var d := _sum_abs(o - settled)
		seq.append(snappedf(d, 0.01))
		if d > prev + 0.5:
			mono = false
			worst_jump = maxf(worst_jump, d - prev)
		prev = d
	_ck("S3", mono, "MONOTONIC start=%.1fpx seq=%s%s" % [
		peak, str(seq), "" if mono else "  MAX_REBOUND=%.2fpx" % worst_jump])

	# ── S2：落定后 offset == _clamp(player_centered)，且在本 lot 的合法区间内 ──
	var off_end: Vector2 = cam.get("offset")
	var clamp_end: Vector2 = cam.call("_clamp", P_MILL_IN - VIEW * 0.5)
	_ck("S2",
		absf(off_end.x - clamp_end.x) <= 0.5 and absf(off_end.y - clamp_end.y) <= 0.5 \
			and _in_lot(off_end, lot_a3),
		"SETTLED offset=%s clamp(player_centered)=%s lot=%s settle_t=%.2f" % [
			str(off_end), str(clamp_end), str(lot_a3), float(cam.get("settle_t"))])
	print("S2_STATE settle_from=%s settle_to=%s player_centered=%s" % [
		str(cam.get("settle_from")), str(cam.get("settle_to")), str(centered)])

	# ── S6：全程 target_pos 世界坐标零位移（本作核心承诺的回归保护）──
	_ck("S6", moved <= 1e-6, "TARGET_NO_WORLD_MOVE pre=%s post=%s dist=%.9f" % [
		str(pre_pos), str(post_pos), moved])


# ────────────────────────────── S7 进屋 ──────────────────────────────

## 户外（院子）→ 室内：进入瞬间居中，之后落到 lot 内。
func _run_s7_enter() -> void:
	_place(2, P_MILL_YARD)
	_step(200)
	var before_inside := bool(world.call("is_interior"))
	var off_out: Vector2 = cam.get("offset")

	tl.char_pos = P_MILL_IN
	inst.call("_refresh_all")
	world.call("refresh_interior")
	cam.call("set_target", P_MILL_IN)
	_step(1)
	var scr := _screen_of(P_MILL_IN)
	var t0 := float(cam.get("settle_t"))
	_step(40)
	var lot: Rect2 = world.call("interior_lot_rect")
	var want: Vector2 = cam.call("_clamp", P_MILL_IN - VIEW * 0.5)
	var off_end: Vector2 = cam.get("offset")
	_ck("S7",
		(not before_inside) and t0 >= 0.0 \
			and absf(scr.x - CENTER.x) <= 1.5 and absf(scr.y - CENTER.y) <= 1.5 \
			and absf(off_end.x - want.x) <= 0.5 and absf(off_end.y - want.y) <= 0.5 \
			and _in_lot(off_end, lot),
		"ENTER before_inside=%s offset_out=%s first_frame_screen=%s settle_t=%.2f → offset=%s clamp=%s lot=%s interior=%s" % [
			str(before_inside), str(off_out), str(scr), t0, str(off_end), str(want),
			str(lot), String(world.get("interior_house"))])


# ────────────────────────────── S5 户外切帧 ──────────────────────────────

## 户外切帧：offset 必须逐位相等，且不进入过渡态。
func _run_s5_outdoor() -> void:
	_place(0, P_OUT)
	_step(200)   # 从室内场景过来，先让（可能的）过渡收尾 + 常规跟随收敛
	var before: Vector2 = cam.get("offset")
	var settle_before := float(cam.get("settle_t"))

	tl.index = 1
	inst.call("_refresh_all")
	world.call("refresh_interior")
	_step(1)
	var after: Vector2 = cam.get("offset")
	var f: Variant = world.get("frame")
	var fid: String = String(f.get("id")) if f != null else ""
	_ck("S5",
		settle_before < 0.0 and float(cam.get("settle_t")) < 0.0 \
			and before.x == after.x and before.y == after.y \
			and String(world.get("interior_house")) == "",
		"OUTDOOR_FRAME before=%s after=%s bitwise_equal=%s settle_before=%.1f settle_after=%.1f frame=%s interior=%s" % [
			str(before), str(after), str(before.x == after.x and before.y == after.y),
			settle_before, float(cam.get("settle_t")), fid,
			String(world.get("interior_house"))])


# ────────────────────────────── S4 取消 ──────────────────────────────

## 过渡中把玩家推移 4px ⇒ 下一帧 settle_t 立刻归 -1，offset 开始跟玩家。
## 用 market（lot 1344×896 > 视口）才能看出「跟」：镜头在这个 lot 里是能真的滑的。
func _run_s4_cancel() -> void:
	_place(3, P_MARKET)
	_step(200)
	var pre: Vector2 = cam.get("offset")

	inst.call("_step_time", 1)       # A4 → A5：同一栋 market，lot 不变 ⇒ 只靠 frame.id 触发
	world.call("refresh_interior")
	var centered: Vector2 = P_MARKET - VIEW * 0.5
	_step(1)
	var off0: Vector2 = cam.get("offset")
	var t0 := float(cam.get("settle_t"))
	_step(2)
	var off1: Vector2 = cam.get("offset")

	tl.char_pos = P_MARKET_4
	inst.call("_refresh_all")
	world.call("refresh_interior")
	cam.call("set_target", P_MARKET_4)
	_step(1)
	var off2: Vector2 = cam.get("offset")
	var t2 := float(cam.get("settle_t"))
	var settled2: Vector2 = cam.call("_clamp", P_MARKET_4 - VIEW * 0.5)
	var d1 := _sum_abs(off1 - settled2)
	var d2 := _sum_abs(off2 - settled2)
	_ck("S4",
		t0 >= 0.0 and _sum_abs(off0 - centered) <= 0.01 \
			and t2 < 0.0 and off2.x > off1.x + 0.1 and d2 < d1,
		"CANCEL pre=%s trigger_offset=%s(settle_t=%.3f) → mid=%s → push+4px → %s(settle_t=%.1f) settle_to=%s dist %.2f→%.2f" % [
			str(pre), str(off0), t0, str(off1), str(off2), t2, str(settled2), d1, d2])


# ────────────────────────────── S8 时间轴 ──────────────────────────────

## time_mode == true 且屋内切帧：过渡照走；结束后 frozen_offset == settled_target（不留旧冻结值）。
func _run_s8_time_mode() -> void:
	_place(1, P_MILL_IN)
	_step(200)
	tl.toggle_axis()                  # SPACE → TIME：_on_axis_changed 会 set_time_mode(true)
	var frozen0: Vector2 = cam.get("frozen_offset")

	inst.call("_step_time", 1)        # A2 → A3（室内切帧）
	world.call("refresh_interior")
	_step(1)
	var t0 := float(cam.get("settle_t"))
	_step(40)
	var off_end: Vector2 = cam.get("offset")
	var frozen_after: Vector2 = cam.get("frozen_offset")
	var want: Vector2 = cam.call("_clamp", P_MILL_IN - VIEW * 0.5)
	_ck("S8",
		t0 >= 0.0 and float(cam.get("time_mode")) \
			and absf(frozen_after.x - want.x) <= 0.5 and absf(frozen_after.y - want.y) <= 0.5 \
			and absf(off_end.x - want.x) <= 0.5 and absf(off_end.y - want.y) <= 0.5,
		"TIME_MODE settle_t_at_cut=%.2f frozen0=%s frozen_after=%s offset=%s settled=%s" % [
			t0, str(frozen0), str(frozen_after), str(off_end), str(want)])
	tl.toggle_axis()                  # 还原 SPACE（S8 是最后一条，不把状态留给谁）


# ────────────────────────────── 工具 ──────────────────────────────

## 摆站位：写帧 + 坐标 → 重算 WorldView（真实游戏里这一步在 WorldView._process）→ 同步 target。
func _place(frame_idx: int, pos: Vector2) -> void:
	tl.index = frame_idx
	tl.char_pos = pos
	inst.call("_refresh_all")
	world.call("refresh_interior")
	cam.call("set_target", pos)


## 手动步进相机（相机已 set_process(false)）。
func _step(n: int) -> void:
	for _i in n:
		cam.call("_process", DT)


## 玩家世界坐标 → 屏幕像素（camera_rig._apply 用 position = -offset.floor()）。
func _screen_of(p: Vector2) -> Vector2:
	var o: Vector2 = cam.get("offset")
	return p - Vector2(floorf(o.x), floorf(o.y))


func _sum_abs(v: Vector2) -> float:
	return absf(v.x) + absf(v.y)


## 独立算「这个 offset 是不是本 lot 的合法落点」（不复用 camera_rig 的夹取代码）：
##   lot 某一轴塞不下视口 ⇒ 该轴必须正好居中；塞得下 ⇒ 落在 [lo, lo+size-view]。
func _in_lot(o: Vector2, lot: Rect2) -> bool:
	var lo := lot.position
	var sz := lot.size
	var xok := false
	if sz.x > VIEW.x:
		xok = o.x >= lo.x - 0.5 and o.x <= lo.x + sz.x - VIEW.x + 0.5
	else:
		xok = absf(o.x - (lo.x + sz.x * 0.5 - VIEW.x * 0.5)) <= 0.5
	var yok := false
	if sz.y > VIEW.y:
		yok = o.y >= lo.y - 0.5 and o.y <= lo.y + sz.y - VIEW.y + 0.5
	else:
		yok = absf(o.y - (lo.y + sz.y * 0.5 - VIEW.y * 0.5)) <= 0.5
	return xok and yok


func _ck(name: String, ok: bool, detail: String) -> void:
	checks += 1
	if not ok:
		fails += 1
	print("%s %s  %s" % ["PASS" if ok else "FAIL", name, detail])